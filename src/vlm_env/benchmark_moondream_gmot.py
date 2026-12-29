"""ローカルのMoondream 2でGMOT-40の対象名指定検出を計測する。"""

from __future__ import annotations

import argparse
import importlib
import json
import math
import sys
import time
from collections import defaultdict
from dataclasses import asdict, dataclass
from enum import IntEnum, StrEnum
from pathlib import Path
from types import ModuleType
from typing import TYPE_CHECKING, Protocol

from vlm_env.benchmark_florence import BenchmarkDefault, Detection, save_overlay
from vlm_env.benchmark_florence_gmot import (
    CATEGORY_ALIASES,
    IOU_THRESHOLD,
    LABEL_ARCHIVE_SHA256,
    load_samples,
    match_boxes,
    save_contact_sheets,
    summarize,
)

if TYPE_CHECKING:
    from PIL.Image import Image


class MoondreamSetting(StrEnum):
    """検証時に固定する配布版、入力と自由記述プロンプト。"""

    MODEL = "vikhyatk/moondream2"
    REVISION = "5d6c926f44e26b07957b0dd315bbedcb4c17a5fe"
    TOKENIZER_REVISION = "35192e10a54e36eabe0a7cc57a2c1aab371cafc5"
    STOCK_IMAGE = "stock-3/img1/000001.jpg"
    BALL_IMAGE = "ball-0/img1/000132.jpg"
    QUERY = "List the visible objects, their approximate positions, and distinguishing appearance. Answer in three short bullets."


class MoondreamLimit(IntEnum):
    """モデルAPIに渡す検出とテキスト生成の上限。"""

    MAX_OBJECTS = 50
    SPECIAL_OBJECTS = 1
    QUERY_TOKENS = 96


class ObjectPrompt(StrEnum):
    """推論前に固定したGMOT-40のカテゴリ別検索語。"""

    AIRPLANE = "aircraft"
    BALL = "ball"
    BALLOON = "balloon"
    BIRD = "bird"
    BOAT = "boat"
    CAR = "car"
    FISH = "fish"
    INSECT = "insect"
    PERSON = "person"
    STOCK = "animal"
    BILLIARD = "billiard ball"
    WOLF = "wolf"
    BISON = "bison"


class Detector(Protocol):
    """公式Moondream検出APIのうち計測に使う呼び出し。"""

    def detect(self, image: Image, object: str, settings: dict[str, int]) -> dict[str, list[dict[str, float]]]:
        """指定ラベルの座標を取得する。

        Args:
            image: RGB画像
            object: 検出対象の名前
            settings: 検出数上限
        Returns: 正規化座標を使う公式応答
        """
        ...


@dataclass(frozen=True)
class DetectionTrial:
    """元画像での検出結果と1フレーム分の計測値。"""

    elapsed_seconds: float
    width: int
    height: int
    prompt: str
    raw_prediction: dict[str, list[dict[str, float]]]
    detections: list[Detection]
    discarded_boxes: int
    reached_object_limit: bool
    cuda_allocated_peak_mib: float
    cuda_reserved_peak_mib: float


def convert_boxes(
    boxes: list[dict[str, float]], width: int, height: int, label: str,
) -> list[Detection]:
    """正規化xyxyを画像内の有効なピクセル座標に変換する。

    Args:
        boxes: Moondreamが返した座標の一覧
        width: 入力画像の幅
        height: 入力画像の高さ
        label: モデルに渡した検索語
    Returns: 有限かつ面積が正の枠
    """
    detections = []
    for box in boxes:
        coordinates = (box["x_min"], box["y_min"], box["x_max"], box["y_max"])
        if not all(math.isfinite(value) for value in coordinates):
            continue
        left, top, right, bottom = (min(1.0, max(0.0, value)) for value in coordinates)
        if left < right and top < bottom:
            detections.append(Detection(label, (left * width, top * height, right * width, bottom * height)))
    return detections


def measure_detection(path: Path, detector: Detector, prompt: str, limit: int) -> DetectionTrial:
    """画像の読込から座標のCPU上への取り出しまでの時間とメモリを計測する。

    Args:
        path: 元画像のパス
        detector: ロード済みMoondream 2
        prompt: 検出対象の名前
        limit: 検出の最大件数
    Returns: 生応答、変換した座標、時間、GPUピーク
    """
    import torch
    from PIL import Image

    torch.cuda.synchronize()
    torch.cuda.reset_peak_memory_stats()
    started = time.perf_counter()
    with Image.open(path) as source:
        image = source.convert("RGB")
    with torch.inference_mode():
        prediction = detector.detect(image, prompt, settings={"max_objects": limit})
    raw_boxes = prediction["objects"]
    detections = convert_boxes(raw_boxes, image.width, image.height, prompt)
    torch.cuda.synchronize()
    return DetectionTrial(
        time.perf_counter() - started, image.width, image.height, prompt, prediction, detections,
        len(raw_boxes) - len(detections), len(raw_boxes) == limit,
        torch.cuda.max_memory_allocated() / BenchmarkDefault.BYTES_PER_MIB,
        torch.cuda.max_memory_reserved() / BenchmarkDefault.BYTES_PER_MIB,
    )


def main() -> None:
    """オフラインで120枚の検出、固定フレームの補足検出と画像質問応答を行う。

    Args: なし
    Returns: なし
    """
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--images", type=Path, required=True)
    parser.add_argument("--track-label-zip", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--local-model", type=Path, required=True)
    args = parser.parse_args()
    if not args.local_model.is_dir() or args.local_model.name != MoondreamSetting.REVISION:
        parser.error(f"--local-model には固定リビジョン {MoondreamSetting.REVISION} を指定してください")
    samples = load_samples(args.images, args.track_label_zip)
    args.output.mkdir(parents=True, exist_ok=True)

    import psutil
    import torch
    import transformers
    from huggingface_hub import try_to_load_from_cache
    from PIL import Image

    tokenizer = try_to_load_from_cache("moondream/starmie-v1", "tokenizer.json", revision="main")
    if not isinstance(tokenizer, str) or Path(tokenizer).parent.name != MoondreamSetting.TOKENIZER_REVISION:
        parser.error(f"Starmieの固定リビジョン {MoondreamSetting.TOKENIZER_REVISION} のキャッシュが必要です")

    # Transformers 4.57のローカル動的ロードは間接importをコピーしない。固定版を直接パッケージとして読む。
    package = ModuleType("moondream_snapshot")
    package.__path__ = [str(args.local_model)]
    sys.modules[package.__name__] = package
    runtime = importlib.import_module("moondream_snapshot.hf_moondream")
    process = psutil.Process()
    torch.cuda.synchronize()
    torch.cuda.reset_peak_memory_stats()
    started = time.perf_counter()
    model = runtime.HfMoondream.from_pretrained(
        args.local_model, local_files_only=True, use_safetensors=True, dtype=torch.bfloat16,
        device_map={"": "cuda"},
    ).eval()
    torch.cuda.synchronize()
    settings = {
        "model": MoondreamSetting.MODEL,
        "revision": MoondreamSetting.REVISION,
        "starmie_revision": MoondreamSetting.TOKENIZER_REVISION,
        "prompts": {category: ObjectPrompt[category.upper()] for category in CATEGORY_ALIASES},
        "detection_labels": "query_terms",
        "max_objects": MoondreamLimit.MAX_OBJECTS,
        "dtype": str(model.dtype),
        "model_parameter_count": model.num_parameters(),
        "torch": torch.__version__,
        "transformers": transformers.__version__,
        "gpu": torch.cuda.get_device_name(),
        "vision_crop_size": model.model.config.vision.crop_size,
        "vision_max_local_crops": model.model.config.vision.max_crops,
        "num_warmup_frames": BenchmarkDefault.WARMUP_RUNS,
        "load_seconds": time.perf_counter() - started,
        "load_cuda_allocated_peak_mib": torch.cuda.max_memory_allocated() / BenchmarkDefault.BYTES_PER_MIB,
        "load_cuda_reserved_peak_mib": torch.cuda.max_memory_reserved() / BenchmarkDefault.BYTES_PER_MIB,
        "cpu_rss_after_load_mib": process.memory_info().rss / BenchmarkDefault.BYTES_PER_MIB,
        "track_label_sha256": LABEL_ARCHIVE_SHA256,
        "iou_threshold": IOU_THRESHOLD,
    }
    for _ in range(BenchmarkDefault.WARMUP_RUNS):
        measure_detection(args.images / MoondreamSetting.STOCK_IMAGE, model, ObjectPrompt.STOCK, MoondreamLimit.MAX_OBJECTS)

    records = []
    results_by_category = defaultdict(list)
    for sample in samples:
        prompt = ObjectPrompt[sample.category.upper()]
        frame = measure_detection(sample.path, model, prompt, MoondreamLimit.MAX_OBJECTS)
        matches = match_boxes(
            [target.bbox_xyxy for target in sample.targets],
            [detection.bbox_xyxy for detection in frame.detections],
        )
        results_by_category[sample.category].append(frame)
        records.append({
            "category": sample.category, "sequence": sample.sequence, "quartile": sample.quartile,
            "image": sample.path.relative_to(args.images).as_posix(),
            "targets": [asdict(target) for target in sample.targets],
            "frame": asdict(frame), "matches": [asdict(match) for match in matches],
        })
        if sample.sequence.endswith("-3") and sample.quartile == 3:
            print(f"{sample.category}: {len(results_by_category[sample.category])}/12 frames", flush=True)
    settings["cpu_rss_after_frames_mib"] = process.memory_info().rss / BenchmarkDefault.BYTES_PER_MIB
    summary = {
        "settings": settings,
        "by_category": {
            category: summarize([row for row in records if row["category"] == category], frames, score_labels=False)
            for category, frames in results_by_category.items()
        },
        "overall": summarize(
            records, [frame for frames in results_by_category.values() for frame in frames], score_labels=False,
        ),
    }
    save_contact_sheets(
        args.images, args.output, records, "Moondream 2 detect(image, category)",
        "moondream2-gmot40-categories", input_labels=True,
    )

    stock = args.images / MoondreamSetting.STOCK_IMAGE
    special = [
        measure_detection(stock, model, prompt, MoondreamLimit.SPECIAL_OBJECTS)
        for prompt in (ObjectPrompt.WOLF, ObjectPrompt.BISON)
    ]
    for frame in special:
        save_overlay(stock, args.output / f"moondream2-stock-{frame.prompt}.png", frame.detections)
    ball = measure_detection(args.images / MoondreamSetting.BALL_IMAGE, model, ObjectPrompt.BILLIARD, MoondreamLimit.MAX_OBJECTS)
    selected_ball = next(sample for sample in samples if sample.path == args.images / MoondreamSetting.BALL_IMAGE)
    ball_matches = match_boxes([item.bbox_xyxy for item in selected_ball.targets], [box.bbox_xyxy for box in ball.detections])

    torch.cuda.synchronize()
    torch.cuda.reset_peak_memory_stats()
    query_started = time.perf_counter()
    with Image.open(stock) as source:
        image = source.convert("RGB")
    with torch.inference_mode():
        response = model.query(image, MoondreamSetting.QUERY, reasoning=False, settings={
            "max_tokens": MoondreamLimit.QUERY_TOKENS, "temperature": 0.0, "top_p": 0.0,
        })
    torch.cuda.synchronize()
    supplemental = {
        "stock_image": MoondreamSetting.STOCK_IMAGE,
        "stock_detections": [asdict(frame) for frame in special],
        "ball_image": MoondreamSetting.BALL_IMAGE,
        "ball_detection": asdict(ball),
        "ball_matches": [asdict(item) for item in ball_matches],
        "query": MoondreamSetting.QUERY,
        "query_response": response,
        "query_elapsed_seconds": time.perf_counter() - query_started,
        "query_cuda_allocated_peak_mib": torch.cuda.max_memory_allocated() / BenchmarkDefault.BYTES_PER_MIB,
        "query_cuda_reserved_peak_mib": torch.cuda.max_memory_reserved() / BenchmarkDefault.BYTES_PER_MIB,
    }
    for filename, payload in (("summary.json", summary), ("frames.json", records), ("supplemental.json", supplemental)):
        (args.output / filename).write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
