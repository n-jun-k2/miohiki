"""画像1枚とプロンプトでQwenの画像対応モデルを試す簡易CLI。"""

from __future__ import annotations

import argparse
import json
import re
import time
from dataclasses import asdict, dataclass
from enum import IntEnum, StrEnum
from pathlib import Path
from typing import Sequence


class DefaultModel(StrEnum):
    """既定の推論モデル。"""

    QWEN3_VL_2B_INSTRUCT = "Qwen/Qwen3-VL-2B-Instruct"


class DefaultMaxNewTokens(IntEnum):
    """既定の最大生成トークン数。"""

    VALUE = 256


class Quantization(StrEnum):
    """重みの量子化方式。"""

    NONE = "none"
    NF4 = "nf4"


class ModelType(StrEnum):
    """対応するHugging Faceのモデル形式。"""

    QWEN3_VL = "qwen3_vl"
    QWEN3_5 = "qwen3_5"


class GroundingScale(IntEnum):
    """Qwen画像対応モデルの座標スケール。"""

    NORMALIZED_MAX = 1000


@dataclass(frozen=True)
class InferenceResult:
    """画像推論結果と簡易プロファイルを保持する。"""

    model_id: str
    quantization: Quantization
    image_path: str
    image_width: int
    image_height: int
    prompt: str
    model_load_seconds: float
    inference_seconds: float
    generated_tokens: int
    gpu_memory_load_allocated_peak_mib: float | None
    gpu_memory_load_reserved_peak_mib: float | None
    cpu_ram_before_inference_mib: float
    cpu_ram_after_inference_mib: float
    gpu_memory_allocated_peak_mib: float | None
    gpu_memory_reserved_peak_mib: float | None
    output: str
    model_revision: str | None
    do_sample: bool
    thinking_disabled: bool
    image_grid_thw: list[int]


def build_parser() -> argparse.ArgumentParser:
    """コマンドライン引数のパーサーを作る。

    Args: なし
    Returns: CLI引数を解釈するArgumentParser
    """
    parser = argparse.ArgumentParser(
        description="画像1枚とプロンプトをQwen3-VLまたはQwen3.5へ渡し、応答と推論時間を表示します。"
    )
    parser.add_argument("--image", required=True, type=Path, help="入力画像のパス")
    parser.add_argument("--prompt", required=True, help="画像についてモデルへ渡す指示")
    parser.add_argument(
        "--model",
        default=DefaultModel.QWEN3_VL_2B_INSTRUCT,
        help="Qwen3-VLまたはQwen3.5形式のHugging FaceモデルID",
    )
    parser.add_argument("--revision", help="Hugging Faceのモデルとプロセッサの版")
    parser.add_argument("--greedy", action="store_true", help="サンプリングを無効にする")
    parser.add_argument(
        "--max-new-tokens",
        type=int,
        default=DefaultMaxNewTokens.VALUE,
        help="最大生成トークン数",
    )
    parser.add_argument(
        "--quantization", type=Quantization, choices=list(Quantization),
        default=Quantization.NONE, help="重みの量子化方式。nf4 はCUDA上で4bit量子化する",
    )
    parser.add_argument("--output-json", type=Path, help="指定時、結果をJSONファイルにも保存")
    parser.add_argument(
        "--output-bbox-image", type=Path,
        help="label と bbox_2d を含むJSON応答を元画像に描き、PNGとして保存",
    )
    return parser


def parse_grounding_object(pairs: list[tuple[str, object]]) -> dict[str, object]:
    """競合する重複キーによる認識結果の上書きを防ぐ。

    Args:
        pairs: JSONオブジェクトのキーと値。重複も残した状態で渡される
    Returns: 重複時に値が一致することを確認したJSONオブジェクト
    """
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result and result[key] != value:
            raise ValueError(f"JSONキー {key} が異なる値で重複しています")
        result[key] = value
    return result


def parse_grounding_output(output: str) -> list[tuple[str, tuple[int, int, int, int]]]:
    """検出ラベルと正規化座標が入ったモデル応答を検証する。

    Args:
        output: JSON配列またはJSONコードブロックの応答
    Returns: 検証済みのラベルと座標の組
    """
    fenced = re.fullmatch(r"```(?:json)?\s*(.*?)\s*```", output.strip(), re.DOTALL)
    items = json.loads(
        fenced.group(1) if fenced else output,
        object_pairs_hook=parse_grounding_object,
    )
    if not isinstance(items, list):
        raise ValueError("応答の最上位はJSON配列である必要があります")

    detections = []
    for index, item in enumerate(items, start=1):
        if not isinstance(item, dict):
            raise ValueError(f"検出 {index}: JSONオブジェクトが必要です")
        label, coords = item.get("label"), item.get("bbox_2d")
        if not isinstance(label, str) or not label.strip():
            raise ValueError(f"検出 {index}: label が空または文字列ではありません")
        if not isinstance(coords, list) or len(coords) != 4 or not all(
            type(value) is int and 0 <= value <= GroundingScale.NORMALIZED_MAX
            for value in coords
        ):
            raise ValueError(f"検出 {index}: bbox_2d に0〜1000の整数が4個必要です")
        left, top, right, bottom = coords
        if left >= right or top >= bottom:
            raise ValueError(f"検出 {index}: BBOXの左上と右下の順序が不正です")
        detections.append((label.strip(), (left, top, right, bottom)))
    return detections


def save_grounding_image(image_path: Path, output: str, destination: Path) -> None:
    """モデルの座標を元画像のピクセル座標に変換し、ラベル付きPNGを保存する。

    Args:
        image_path: 推論に使った元画像
        output: モデルの座標付き応答
        destination: 描画したPNGの保存先
    Returns: なし
    """
    from PIL import Image, ImageDraw, ImageFont

    detections = parse_grounding_output(output)
    with Image.open(image_path) as source:
        image = source.convert("RGB")
    draw = ImageDraw.Draw(image)
    scale = GroundingScale.NORMALIZED_MAX
    font_size = max(16, image.width // 85)
    font = ImageFont.load_default(size=font_size)
    for index, (label, (x_min, y_min, x_max, y_max)) in enumerate(detections, start=1):
        left = min(image.width - 1, round(x_min * image.width / scale))
        top = min(image.height - 1, round(y_min * image.height / scale))
        right = min(image.width - 1, round(x_max * image.width / scale))
        bottom = min(image.height - 1, round(y_max * image.height / scale))
        box = (left, top, right, bottom)
        draw.rectangle(box, outline="black", width=5)
        draw.rectangle(box, outline="#56E6FF", width=3)
        caption = f"{index}. {' '.join(label.split())}"
        caption_width = min(image.width, round(draw.textlength(caption, font=font)) + 10)
        caption_left = min(left, image.width - caption_width)
        caption_top = max(0, top - font_size - 8)
        draw.rectangle(
            (caption_left, caption_top, caption_left + caption_width, caption_top + font_size + 7),
            fill="#082437",
        )
        draw.text((caption_left + 5, caption_top + 3), caption, fill="white", font=font)
    image.save(destination, format="PNG")


def run_inference(
    image_path: Path,
    prompt: str,
    model_id: str,
    max_new_tokens: int,
    quantization: Quantization = Quantization.NONE,
    revision: str | None = None,
    greedy: bool = False,
) -> InferenceResult:
    """モデルをロードして画像1枚の推論を実行し、計測値と応答を返す。

    Args:
        image_path: 入力画像のローカルパス
        prompt: 画像についてモデルへ渡す指示
        model_id: Hugging Face上のモデルID
        max_new_tokens: 応答に許可する最大生成トークン数
        quantization: 重みの量子化方式
        revision: モデルとプロセッサの取得元の版
        greedy: サンプリングを無効にするか
    Returns: 応答テキストとロード・推論時間、利用可能なメモリ計測値
    """
    import psutil
    import torch
    from PIL import Image
    from transformers import (
        AutoConfig,
        AutoModelForImageTextToText,
        AutoProcessor,
        BitsAndBytesConfig,
    )

    if not image_path.is_file():
        raise FileNotFoundError(f"入力画像がありません: {image_path}")

    with Image.open(image_path) as source_image:
        image = source_image.convert("RGB")
    image_width, image_height = image.size

    process = psutil.Process()
    cuda_available = torch.cuda.is_available()
    quantization_config = None
    if quantization == Quantization.NF4:
        if not cuda_available:
            raise RuntimeError("NF4量子化にはCUDA対応GPUが必要です")
        quantization_config = BitsAndBytesConfig(
            load_in_4bit=True,
            bnb_4bit_quant_type=Quantization.NF4,
            bnb_4bit_compute_dtype=torch.bfloat16,
            bnb_4bit_use_double_quant=True,
        )
    if cuda_available:
        torch.cuda.reset_peak_memory_stats()
    load_started_at = time.perf_counter()
    config = AutoConfig.from_pretrained(model_id, revision=revision)
    if config.model_type not in {ModelType.QWEN3_VL, ModelType.QWEN3_5}:
        raise ValueError(f"非対応のモデル形式です: {config.model_type}")
    processor = AutoProcessor.from_pretrained(model_id, revision=revision)
    model = AutoModelForImageTextToText.from_pretrained(
        model_id,
        config=config,
        revision=revision,
        dtype="auto",
        device_map={"": 0} if quantization_config is not None else "auto",
        quantization_config=quantization_config,
    )
    if torch.cuda.is_available():
        torch.cuda.synchronize()
    model_load_seconds = time.perf_counter() - load_started_at
    gpu_memory_load_allocated_peak_mib = None
    gpu_memory_load_reserved_peak_mib = None
    if cuda_available:
        gpu_memory_load_allocated_peak_mib = torch.cuda.max_memory_allocated() / (1024**2)
        gpu_memory_load_reserved_peak_mib = torch.cuda.max_memory_reserved() / (1024**2)

    messages = [
        {
            "role": "user",
            "content": [
                {"type": "image", "image": image},
                {"type": "text", "text": prompt},
            ],
        }
    ]
    thinking_disabled = config.model_type == ModelType.QWEN3_5
    template_options = {"enable_thinking": False} if thinking_disabled else {}
    inputs = processor.apply_chat_template(
        messages,
        tokenize=True,
        add_generation_prompt=True,
        return_tensors="pt",
        return_dict=True,
        **template_options,
    )
    image_grid_thw = inputs["image_grid_thw"][0].tolist()
    inputs = inputs.to(model.device)

    generation_options = {"do_sample": False} if greedy else {}
    do_sample = bool(generation_options.get("do_sample", model.generation_config.do_sample))
    cpu_ram_before_inference_mib = process.memory_info().rss / (1024**2)
    if torch.cuda.is_available():
        torch.cuda.reset_peak_memory_stats()
        torch.cuda.synchronize()
    inference_started_at = time.perf_counter()
    with torch.inference_mode():
        generated_ids = model.generate(**inputs, max_new_tokens=max_new_tokens, **generation_options)
    if torch.cuda.is_available():
        torch.cuda.synchronize()
    inference_seconds = time.perf_counter() - inference_started_at

    prompt_token_count = inputs["input_ids"].shape[1]
    generated_text = processor.decode(
        generated_ids[0, prompt_token_count:],
        skip_special_tokens=True,
    )
    cpu_ram_after_inference_mib = process.memory_info().rss / (1024**2)
    gpu_memory_allocated_peak_mib = None
    gpu_memory_reserved_peak_mib = None
    if torch.cuda.is_available():
        gpu_memory_allocated_peak_mib = torch.cuda.max_memory_allocated() / (1024**2)
        gpu_memory_reserved_peak_mib = torch.cuda.max_memory_reserved() / (1024**2)

    return InferenceResult(
        model_id=model_id,
        quantization=quantization,
        image_path=str(image_path),
        image_width=image_width,
        image_height=image_height,
        prompt=prompt,
        model_load_seconds=model_load_seconds,
        inference_seconds=inference_seconds,
        generated_tokens=generated_ids.shape[1] - prompt_token_count,
        gpu_memory_load_allocated_peak_mib=gpu_memory_load_allocated_peak_mib,
        gpu_memory_load_reserved_peak_mib=gpu_memory_load_reserved_peak_mib,
        cpu_ram_before_inference_mib=cpu_ram_before_inference_mib,
        cpu_ram_after_inference_mib=cpu_ram_after_inference_mib,
        gpu_memory_allocated_peak_mib=gpu_memory_allocated_peak_mib,
        gpu_memory_reserved_peak_mib=gpu_memory_reserved_peak_mib,
        output=generated_text,
        model_revision=revision,
        do_sample=do_sample,
        thinking_disabled=thinking_disabled,
        image_grid_thw=image_grid_thw,
    )


def main(arguments: Sequence[str] | None = None) -> int:
    """CLI引数を検証し、推論結果をJSON形式で出力する。

    Args:
        arguments: テストなどで渡す引数列。Noneならプロセス引数を使う
    Returns: 正常終了時の終了コード
    """
    parser = build_parser()
    parsed = parser.parse_args(arguments)
    if parsed.max_new_tokens <= 0:
        parser.error("--max-new-tokens は1以上を指定してください")
    if not parsed.prompt.strip():
        parser.error("--prompt は空にできません")
    if parsed.output_bbox_image is not None:
        image_destination = parsed.output_bbox_image.resolve()
        occupied_paths = [parsed.image.resolve()]
        if parsed.output_json is not None:
            occupied_paths.append(parsed.output_json.resolve())
        if image_destination in occupied_paths or image_destination.suffix.lower() != ".png":
            parser.error("--output-bbox-image には入力・JSON出力と異なる .png パスを指定してください")

    result = run_inference(
        image_path=parsed.image,
        prompt=parsed.prompt,
        model_id=parsed.model,
        max_new_tokens=parsed.max_new_tokens,
        quantization=parsed.quantization,
        revision=parsed.revision,
        greedy=parsed.greedy,
    )
    serialized_result = json.dumps(asdict(result), ensure_ascii=False, indent=2)
    print(serialized_result)
    if parsed.output_json is not None:
        parsed.output_json.write_text(serialized_result + "\n", encoding="utf-8")
    if parsed.output_bbox_image is not None:
        try:
            save_grounding_image(parsed.image, result.output, parsed.output_bbox_image)
        except ValueError as error:
            parser.exit(1, f"BBOX画像を保存できませんでした: {error}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
