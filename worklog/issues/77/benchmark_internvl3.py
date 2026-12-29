"""InternVL3-1BでGMOT-40の固定画像を説明し、指定対象を枠で示す。"""

from __future__ import annotations

import argparse
import ast
import hashlib
import json
import re
import time
from enum import IntEnum, StrEnum
from pathlib import Path
from typing import TYPE_CHECKING, Callable

if TYPE_CHECKING:
    from PIL.Image import Image as RGBImage
    from torch import Tensor
    from transformers import PreTrainedModel, PreTrainedTokenizerBase


class Setting(IntEnum):
    """推論条件と座標の単位。"""

    TILE = 448
    MAX_TILES = 6
    SCALE = 1000
    MAX_NEW_TOKENS = 128
    WARM_RUNS = 3
    MIB = 1024**2


class Prompt(StrEnum):
    """比較する自由記述と対象指定のプロンプト。"""

    DESCRIBE = "List the visible objects, their approximate positions, and distinguishing appearance. Answer in three short bullets."
    WOLF = "Please provide the bounding box coordinates of the region this sentence describes: <ref>one wolf standing on the left side of the image</ref>"
    BISON = "Please provide the bounding box coordinates of the region this sentence describes: <ref>one bison near the front of the herd on the right side</ref>"


def tiles(image: RGBImage, tile_limit: int) -> list[RGBImage]:
    """元画像の縦横比に近いグリッドを選び、公式例と同じ方法で分割する。

    Args:
        image: RGB画像
        tile_limit: サムネイルを除くタイル上限
    Returns: 448ピクセル四方のタイル
    """
    from PIL import Image

    width, height = image.size
    edge = Setting.TILE
    grids = sorted(
        ((x, y) for x in range(1, tile_limit + 1) for y in range(1, tile_limit + 1) if x * y <= tile_limit),
        key=lambda grid: (grid[0] * grid[1], grid),
    )
    error = float("inf")
    columns, rows = grids[0]
    for x, y in grids:
        difference = abs(width / height - x / y)
        if difference < error or (difference == error and width * height > edge**2 * x * y / 2):
            columns, rows, error = x, y, difference
    enlarged = image.resize((columns * edge, rows * edge), Image.Resampling.BICUBIC)
    parts = [
        enlarged.crop((x * edge, y * edge, (x + 1) * edge, (y + 1) * edge))
        for y in range(rows) for x in range(columns)
    ]
    if len(parts) > 1:
        parts.append(image.resize((edge, edge), Image.Resampling.BICUBIC))
    return parts


def parse_box(answer: str, width: int, height: int) -> dict:
    """1個体を指定した出力の矩形を検証し、元画像に戻す。

    Args:
        answer: モデルの応答
        width: 元画像の幅
        height: 元画像の高さ
    Returns: モデルのラベル、正規化座標と元画像座標
    """
    pairs = re.findall(r"(?:<ref>([^<>]+)</ref>\s*)?<box>([^<>]+)</box>", answer)
    if len(pairs) != 1:
        raise ValueError("1つのboxタグが必要です")
    label, payload = pairs[0]
    boxes = ast.literal_eval(payload)
    if not isinstance(boxes, list) or len(boxes) != 1 or not isinstance(boxes[0], list):
        raise ValueError("1個体の正規化矩形が必要です")
    box = boxes[0]
    if len(box) != 4 or any(type(v) is not int or not 0 <= v <= Setting.SCALE for v in box):
        raise ValueError("範囲内の整数座標4値が必要です")
    left, top, right, bottom = box
    if left >= right or top >= bottom:
        raise ValueError("矩形の面積が0以下です")
    return {"model_label": label or None, "normalized_xyxy": box,
            "pixel_xyxy": [v * axis / Setting.SCALE for v, axis in zip(box, (width, height, width, height), strict=True)]}


def measure(
    path: Path, prompt: Prompt, model: PreTrainedModel, tokenizer: PreTrainedTokenizerBase,
    transform: Callable[[RGBImage], Tensor],
) -> dict:
    """JPEG読込、前処理、推論・応答取得・座標検証とメモリを記録する。

    Args:
        path: JPEGのパス
        prompt: 評価用の指示
        model: ロード済みモデル
        tokenizer: ロード済みトークナイザー
        transform: 各タイルを変換する処理
    Returns: 生の応答、時間、GPUピークと有効なら座標
    """
    import torch
    from PIL import Image

    torch.cuda.synchronize()
    torch.cuda.reset_peak_memory_stats()
    started = time.perf_counter()
    with Image.open(path) as file:
        image = file.convert("RGB")
    pixel_values = torch.stack([transform(part) for part in tiles(image, Setting.MAX_TILES)]).to("cuda", torch.bfloat16)
    torch.cuda.synchronize()
    preprocessed = time.perf_counter()
    with torch.inference_mode():
        answer = model.chat(
            tokenizer, pixel_values, f"<image>\n{prompt}",
            {"max_new_tokens": int(Setting.MAX_NEW_TOKENS), "do_sample": False, "num_beams": 1},
        )
    torch.cuda.synchronize()
    generated = time.perf_counter()
    result = {"prompt": f"<image>\n{prompt}", "answer": answer, "tile_count": pixel_values.shape[0]}
    if prompt != Prompt.DESCRIBE:
        try:
            result["box"] = parse_box(answer, *image.size)
        except (SyntaxError, ValueError) as error:
            result["invalid_box"] = str(error)
    return result | {
        "seconds": time.perf_counter() - started, "preprocess_seconds": preprocessed - started,
        "chat_seconds": generated - preprocessed,
        "allocated_mib": torch.cuda.max_memory_allocated() / Setting.MIB,
        "reserved_mib": torch.cuda.max_memory_reserved() / Setting.MIB,
    }


def main() -> None:
    """ロード、単発と反復の推論を測り、出力と予測PNGを保存する。

    Args: なし
    Returns: なし
    """
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", type=Path, required=True)
    parser.add_argument("--image", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)

    import psutil
    import torch
    import transformers
    from PIL import Image, ImageDraw, ImageFont
    from torchvision import transforms
    from transformers import AutoModel, AutoTokenizer

    transform = transforms.Compose([
        transforms.ToTensor(),
        transforms.Normalize((0.485, 0.456, 0.406), (0.229, 0.224, 0.225)),
    ])
    process = psutil.Process()
    torch.cuda.synchronize()
    torch.cuda.reset_peak_memory_stats()
    started = time.perf_counter()
    tokenizer = AutoTokenizer.from_pretrained(args.model, local_files_only=True, use_fast=False, trust_remote_code=True)
    model = AutoModel.from_pretrained(
        args.model, local_files_only=True, trust_remote_code=True, use_safetensors=True,
        dtype=torch.bfloat16, use_flash_attn=False, low_cpu_mem_usage=True,
    ).eval().cuda()
    torch.cuda.synchronize()
    load = {
        "seconds": time.perf_counter() - started, "cpu_rss_mib": process.memory_info().rss / Setting.MIB,
        "allocated_mib": torch.cuda.max_memory_allocated() / Setting.MIB,
        "reserved_mib": torch.cuda.max_memory_reserved() / Setting.MIB,
    }
    first = measure(args.image, Prompt.DESCRIBE, model, tokenizer, transform)
    runs = {prompt.name: [
        measure(args.image, prompt, model, tokenizer, transform) for _ in range(Setting.WARM_RUNS)
    ] for prompt in Prompt}
    payload = {
        "revision": args.model.name, "torch": torch.__version__, "transformers": transformers.__version__,
        "gpu": torch.cuda.get_device_name(), "image_sha256": hashlib.sha256(args.image.read_bytes()).hexdigest(),
        "load": load, "first_description": first, "runs": runs,
        "cpu_rss_end_mib": process.memory_info().rss / Setting.MIB,
    }
    (args.output / "results.json").write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    with Image.open(args.image) as file:
        image = file.convert("RGB")
    draw = ImageDraw.Draw(image)
    font = ImageFont.load_default(size=24)
    boxes_found = False
    for query, color in (("WOLF", "#64ecff"), ("BISON", "#ffb03d")):
        box = runs[query][0].get("box")
        if box is None:
            continue
        boxes_found = True
        coordinates = box["pixel_xyxy"]
        draw.rectangle(coordinates, outline=color, width=4)
        draw.text((coordinates[0], max(0, coordinates[1] - 28)), f"Query: {query.lower()}",
                  font=font, fill=color, stroke_width=2, stroke_fill="black")
    if boxes_found:
        draw.text((16, image.height - 32), "GMOT-40 (Bai et al., CVPR 2021), CC BY-NC-SA 4.0 | prediction boxes added",
                  font=font, fill="white", stroke_width=2, stroke_fill="black")
        image.save(args.output / "internvl3-bbox.png")


if __name__ == "__main__":
    main()
