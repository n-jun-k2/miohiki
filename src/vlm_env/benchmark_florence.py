"""常駐Florence-2-baseの画像読み込みからBBOX取得までを計測する。"""

from __future__ import annotations

import argparse
import json
import math
import re
import statistics
import time
from dataclasses import asdict, dataclass
from enum import IntEnum, StrEnum
from pathlib import Path
from typing import TYPE_CHECKING, Protocol, Sequence

if TYPE_CHECKING:
    import torch
    from PIL import Image
    from transformers import Florence2ForConditionalGeneration, Florence2Processor


class FlorenceSetting(StrEnum):
    """比較時に固定するモデル・タスク。"""

    MODEL = "florence-community/Florence-2-base"
    REVISION = "00921df66db728a9ceb750f5eca43e5c203a2051"
    FINE_TUNED_MODEL = "florence-community/Florence-2-base-ft"
    FINE_TUNED_REVISION = "0b03b6f15a4a211370fb204aee4e7dd48887ea37"
    PROMPT = "<OD>"


class BenchmarkDefault(IntEnum):
    """測定の既定値。"""

    WARMUP_RUNS = 3
    WARM_TRIALS = 20
    MAX_NEW_TOKENS = 512
    NUM_BEAMS = 1
    THRESHOLD_SECONDS = 1
    PERCENTILE = 95
    PERCENT_SCALE = 100
    BYTES_PER_MIB = 1024**2


@dataclass(frozen=True)
class Detection:
    """元画像上で検証済みの予測枠。"""

    label: str
    bbox_xyxy: tuple[float, float, float, float]


@dataclass(frozen=True)
class FrameResult:
    """描画・保存を除いた1フレームの計測結果。"""

    elapsed_seconds: float
    width: int
    height: int
    model_input_height: int
    model_input_width: int
    raw_prediction: str
    generated_tokens: int
    detections: list[Detection]
    cuda_allocated_peak_mib: float
    cuda_reserved_peak_mib: float


class InvalidPrediction(ValueError):
    """座標化できなかったモデルの生応答を保持する。"""

    def __init__(self, message: str, prediction: str, token_count: int) -> None:
        super().__init__(message)
        self.prediction = prediction
        self.token_count = token_count


class MeasuredFrame(Protocol):
    """モデル間で共通に集計する計測値。"""

    @property
    def elapsed_seconds(self) -> float:
        """Args: なし。Returns: 画像読込から座標確定までの秒数。"""
        ...

    @property
    def cuda_allocated_peak_mib(self) -> float:
        """Args: なし。Returns: PyTorchの割り当てピーク（MiB）。"""
        ...

    @property
    def cuda_reserved_peak_mib(self) -> float:
        """Args: なし。Returns: PyTorchの予約ピーク（MiB）。"""
        ...


def compact_location_tokens(prediction: str) -> str:
    """公式の後処理が受け取れるよう座標トークンの区切りを揃える。

    Args:
        prediction: special tokenを残したモデルの生の応答
    Returns: 座標トークン直前の空白だけを除いた応答
    """
    return re.sub(r"\s+(?=<loc_\d+>)", "", prediction)


def validate_detections(parsed: object, width: int, height: int) -> list[Detection]:
    """Florenceの後処理が返した元画像座標を検証する。

    Args:
        parsed: post_process_generation のタスク別出力
        width: 元画像の幅
        height: 元画像の高さ
    Returns: 空でないラベル・矩形の一覧
    """
    if not isinstance(parsed, dict):
        raise ValueError("Florence-2の後処理結果が辞書ではありません")
    objects = parsed.get(FlorenceSetting.PROMPT)
    if not isinstance(objects, dict):
        raise ValueError("Florence-2の<OD>結果がありません")
    boxes, labels = objects.get("bboxes"), objects.get("labels")
    if not isinstance(boxes, list) or not isinstance(labels, list) or not boxes or len(boxes) != len(labels):
        raise ValueError("空のBBOX出力、またはラベル数とBBOX数の不一致")

    detections = []
    for label, box in zip(labels, boxes, strict=True):
        if not isinstance(label, str) or not label.strip():
            raise ValueError("BBOXにラベルがありません")
        if not isinstance(box, (list, tuple)) or len(box) != 4 or not all(
            type(value) in {int, float} and math.isfinite(value) for value in box
        ):
            raise ValueError(f"BBOXの座標形式が不正です: {box!r}")
        left, top, right, bottom = box
        if not (0 <= left < right <= width and 0 <= top < bottom <= height):
            raise ValueError(f"BBOXが画像の範囲外、または矩形が空です: {box!r}")
        detections.append(Detection(label=label.strip(), bbox_xyxy=(left, top, right, bottom)))
    return detections


def measure_frame(
    image_path: Path,
    model: Florence2ForConditionalGeneration,
    processor: Florence2Processor,
    max_new_tokens: int,
) -> FrameResult:
    """JPEGの読み込み開始からCPU上の有効な座標までを計測する。

    Args:
        image_path: 元画像のパス
        model: GPUに常駐するFlorence-2
        processor: ロード済みの前処理・後処理
        max_new_tokens: 生成の上限。到達した試行は成功としない
    Returns: 有効な座標と時間・メモリの計測値
    """
    import torch
    from PIL import Image

    torch.cuda.synchronize()
    torch.cuda.reset_peak_memory_stats()
    started = time.perf_counter()
    with Image.open(image_path) as source:
        image = source.convert("RGB")
    inputs = processor(text=FlorenceSetting.PROMPT, images=image, return_tensors="pt")
    model_height, model_width = inputs["pixel_values"].shape[-2:]
    inputs = inputs.to(model.device, model.dtype)
    with torch.inference_mode():
        generated = model.generate(
            **inputs,
            max_new_tokens=max_new_tokens,
            num_beams=BenchmarkDefault.NUM_BEAMS,
            do_sample=False,
            early_stopping=False,
        )
    # Encoder-decoderの最初のdecoder開始トークンは新規生成分に含めない。
    token_count = generated.shape[-1] - 1
    prediction = processor.batch_decode(generated, skip_special_tokens=False)[0]
    try:
        if token_count >= max_new_tokens:
            raise ValueError("生成上限に達したため、完結したBBOX出力とみなしません")
        parsed = processor.post_process_generation(
            compact_location_tokens(prediction), task=FlorenceSetting.PROMPT, image_size=image.size,
        )
        detections = validate_detections(parsed, image.width, image.height)
    except ValueError as error:
        raise InvalidPrediction(str(error), prediction, token_count) from error
    torch.cuda.synchronize()
    elapsed = time.perf_counter() - started
    return FrameResult(
        elapsed_seconds=elapsed,
        width=image.width,
        height=image.height,
        model_input_height=model_height,
        model_input_width=model_width,
        raw_prediction=prediction,
        generated_tokens=token_count,
        detections=detections,
        cuda_allocated_peak_mib=torch.cuda.max_memory_allocated() / BenchmarkDefault.BYTES_PER_MIB,
        cuda_reserved_peak_mib=torch.cuda.max_memory_reserved() / BenchmarkDefault.BYTES_PER_MIB,
    )


def warm_statistics(trials: Sequence[MeasuredFrame]) -> dict[str, float | int]:
    """ウォーム試行の統計を算出する。

    Args:
        trials: 1件以上の完結した計測結果
    Returns: 試行数、中央値、nearest-rank p95、最大、1秒未満の件数
    """
    timings = sorted(trial.elapsed_seconds for trial in trials)
    p95_index = math.ceil(len(timings) * BenchmarkDefault.PERCENTILE / BenchmarkDefault.PERCENT_SCALE) - 1
    return {
        "trials": len(timings),
        "p50_seconds": statistics.median(timings),
        "p95_seconds": timings[p95_index],
        "max_seconds": timings[-1],
        "under_one_second": sum(value < BenchmarkDefault.THRESHOLD_SECONDS for value in timings),
    }


def save_overlay(image_path: Path, destination: Path, detections: Sequence[Detection]) -> None:
    """予測座標を描画してPNGを保存する。

    Args:
        image_path: 元画像のパス
        destination: PNGの出力先
        detections: 検証済みの予測枠
    Returns: なし
    """
    from PIL import Image, ImageDraw, ImageFont

    with Image.open(image_path) as source:
        image = source.convert("RGB")
    draw = ImageDraw.Draw(image)
    font = ImageFont.load_default(size=24)
    for index, detection in enumerate(detections, start=1):
        label = f"{index}. {detection.label}"
        left, top, right, bottom = detection.bbox_xyxy
        draw.rectangle((left, top, right, bottom), outline="black", width=6)
        draw.rectangle((left, top, right, bottom), outline="#56E6FF", width=3)
        text_top = max(0, top - 29)
        right_text = min(image.width, left + draw.textlength(label, font=font) + 10)
        draw.rectangle((left, text_top, right_text, text_top + 28), fill="#082437")
        draw.text((left + 5, text_top), label, fill="white", font=font)
    image.save(destination, format="PNG")


def main() -> None:
    """常駐モデルの初回・ウォームフレームを実測して保存する。

    Args: なし
    Returns: なし
    """
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--image", type=Path, required=True)
    parser.add_argument("--output-json", type=Path, required=True)
    parser.add_argument("--output-bbox-image", type=Path, required=True)
    parser.add_argument("--warmup", type=int, default=BenchmarkDefault.WARMUP_RUNS)
    parser.add_argument("--trials", type=int, default=BenchmarkDefault.WARM_TRIALS)
    parser.add_argument("--max-new-tokens", type=int, default=BenchmarkDefault.MAX_NEW_TOKENS)
    args = parser.parse_args()
    if args.trials < 1 or args.warmup < 0 or args.max_new_tokens < 1:
        parser.error("試行数・生成上限は1以上、ウォームアップは0以上で指定してください")
    output_paths = {args.image.resolve(), args.output_json.resolve(), args.output_bbox_image.resolve()}
    if len(output_paths) != 3 or args.output_bbox_image.suffix.lower() != ".png":
        parser.error("別々の入力・JSON・PNGパスを指定してください")

    import psutil
    import torch
    import transformers
    from transformers import AutoProcessor, Florence2ForConditionalGeneration

    if not torch.cuda.is_available():
        raise RuntimeError("実測にはCUDA GPUが必要です")
    process = psutil.Process()
    torch.cuda.synchronize()
    torch.cuda.reset_peak_memory_stats()
    load_started = time.perf_counter()
    processor = AutoProcessor.from_pretrained(
        FlorenceSetting.MODEL, revision=FlorenceSetting.REVISION, trust_remote_code=False, use_fast=False,
    )
    model = Florence2ForConditionalGeneration.from_pretrained(
        FlorenceSetting.MODEL, revision=FlorenceSetting.REVISION,
        dtype=torch.float16, use_safetensors=True,
    ).to("cuda").eval()
    torch.cuda.synchronize()
    load_seconds = time.perf_counter() - load_started
    load_allocated = torch.cuda.max_memory_allocated() / BenchmarkDefault.BYTES_PER_MIB
    load_reserved = torch.cuda.max_memory_reserved() / BenchmarkDefault.BYTES_PER_MIB
    rss_after_load = process.memory_info().rss / BenchmarkDefault.BYTES_PER_MIB

    first = measure_frame(args.image, model, processor, args.max_new_tokens)
    for _ in range(args.warmup):
        measure_frame(args.image, model, processor, args.max_new_tokens)
    warm = [measure_frame(args.image, model, processor, args.max_new_tokens) for _ in range(args.trials)]
    result = {
        "model": FlorenceSetting.MODEL,
        "revision": FlorenceSetting.REVISION,
        "prompt": FlorenceSetting.PROMPT,
        "image": str(args.image),
        "dtype": str(model.dtype),
        "torch": torch.__version__,
        "transformers": transformers.__version__,
        "gpu": torch.cuda.get_device_name(),
        "num_beams": BenchmarkDefault.NUM_BEAMS,
        "do_sample": False,
        "max_new_tokens": args.max_new_tokens,
        "load_seconds": load_seconds,
        "load_allocated_peak_mib": load_allocated,
        "load_reserved_peak_mib": load_reserved,
        "cpu_rss_after_load_mib": rss_after_load,
        "cpu_rss_after_frames_mib": process.memory_info().rss / BenchmarkDefault.BYTES_PER_MIB,
        "first": asdict(first),
        "warmup_runs_after_first": args.warmup,
        "warm_summary": warm_statistics(warm),
        "warm_trials": [asdict(trial) for trial in warm],
    }
    args.output_json.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    save_overlay(args.image, args.output_bbox_image, warm[0].detections)
    print(json.dumps({**result["warm_summary"], "first_seconds": first.elapsed_seconds}))


if __name__ == "__main__":
    main()
