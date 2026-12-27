"""GMOT-40のカテゴリ別にFlorence-2の検出位置と返却ラベルを評価する。"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import time
from collections import Counter, defaultdict
from collections.abc import Sequence
from dataclasses import asdict, dataclass
from enum import StrEnum
from pathlib import Path
from zipfile import ZipFile

from vlm_env.benchmark_florence import (
    BenchmarkDefault,
    FlorenceSetting,
    FrameResult,
    InvalidPrediction,
    MeasuredFrame,
    measure_frame,
    warm_statistics,
)


LABEL_ARCHIVE_SHA256 = "aecbca612d696ecd6a536aa381ac45de2d6a57430520fd8418ec15376c0e6515"
IOU_THRESHOLD = 0.5
QUARTILE_NUMERATORS = (1, 2, 3)
SEQUENCES_PER_CATEGORY = 4
# 実測出力の閲覧前に決めたカテゴリ対応。個体ごとの正解種名には使わない。
CATEGORY_ALIASES = {
    "airplane": "airplane|airplanes|aeroplane|plane|planes|aircraft|airliner|jet plane|passenger plane",
    "ball": "ball|balls|soccer ball|football|basketball|volleyball|tennis ball|baseball|ping pong ball|table tennis ball",
    "balloon": "balloon|balloons|party balloon|hot air balloon|water balloon|helium balloon|inflatable balloon",
    "bird": "bird|birds|pigeon|dove|gull|seagull|sparrow|owl|eagle|crow|duck|goose|swan|parrot|pelican",
    "boat": "boat|boats|ship|ships|sailboat|sail boat|motorboat|motor boat|speedboat|yacht|canoe|kayak|ferry|rowboat",
    "car": "car|cars|automobile|automobiles|sedan|sports car|race car|racing car|police car|taxi|hatchback|suv",
    "fish": "fish|fishes|goldfish|koi|carp|salmon|trout|tuna|clownfish|shark|catfish|ray",
    "insect": "insect|insects|ant|bee|wasp|butterfly|moth|beetle|ladybug|fly|dragonfly|grasshopper|mosquito|cockroach|bug",
    "person": "person|people|human|man|men|woman|women|boy|girl|child|pedestrian|adult|player",
    "stock": "",
}
GENERIC_LABELS = set(
    "animal|animals|wild animal|wildlife|mammal|mammals|vehicle|vehicles|object|objects|thing|creature".split("|")
)

Box = tuple[float, float, float, float]


class DetectionCheckpoint(StrEnum):
    """比較する検出向け追加学習版の固定リビジョン。"""

    MODEL = "neuromorphic-research/florence2-base-0.5b-detection"
    REVISION = "9662902398dd6c74e942548955ec5c440eff08c5"


@dataclass(frozen=True)
class Target:
    """追跡正解の個体IDと元画像上の矩形。"""

    track_id: int
    bbox_xyxy: Box


@dataclass(frozen=True)
class Match:
    """GTと予測の1対1対応。添字はフレーム内の配列を参照する。"""

    target_index: int
    prediction_index: int
    iou: float


@dataclass(frozen=True)
class Sample:
    """検証対象のJPEGと、そのフレームの公式追跡正解。"""

    category: str
    sequence: str
    quartile: int
    path: Path
    targets: list[Target]


def sample_quartiles(frame_count: int) -> list[int]:
    """25・50・75%の0始まり位置を切り捨てで選ぶ。"""
    if frame_count < 5:
        raise ValueError("異なる3時点を選ぶには5フレーム以上が必要です")
    return [(frame_count - 1) * numerator // 4 for numerator in QUARTILE_NUMERATORS]


def load_samples(images: Path, archive_path: Path) -> list[Sample]:
    """公式ZIPと0始まりのJPEG名を対応付ける。"""
    digest = hashlib.sha256(archive_path.read_bytes()).hexdigest()
    if digest != LABEL_ARCHIVE_SHA256:
        raise ValueError(f"公式tracking GT ZIPとSHA-256が一致しません: {digest}")
    samples = []
    with ZipFile(archive_path) as archive:
        for category in CATEGORY_ALIASES:
            for index in range(SEQUENCES_PER_CATEGORY):
                sequence = f"{category}-{index}"
                paths = sorted((images / sequence / "img1").glob("*.jpg"))
                if any(path.name != f"{frame:06d}.jpg" for frame, path in enumerate(paths)):
                    raise ValueError(f"0始まりのJPEG連番が不正です: {sequence}")
                selected = dict(zip(sample_quartiles(len(paths)), QUARTILE_NUMERATORS, strict=True))
                targets = defaultdict(list)
                rows = archive.read(f"track_label/{sequence}.txt").decode("ascii").splitlines()
                for row in csv.reader(rows):
                    if not row:
                        continue
                    frame, identity, left, top, width, height = map(int, row[:6])
                    if frame in selected:
                        targets[frame].append(Target(identity, (left, top, left + width, top + height)))
                for frame, quartile in selected.items():
                    samples.append(Sample(category, sequence, quartile, paths[frame], targets[frame]))
    return samples


def intersection_over_union(left: Box, right: Box) -> float:
    """元画像座標で矩形の交差面積を和集合面積で割る。"""
    intersection = max(0, min(left[2], right[2]) - max(left[0], right[0])) * max(
        0, min(left[3], right[3]) - max(left[1], right[1]),
    )
    left_area = (left[2] - left[0]) * (left[3] - left[1])
    right_area = (right[2] - right[0]) * (right[3] - right[1])
    union = left_area + right_area - intersection
    return intersection / union if union > 0 else 0.0


def match_boxes(targets: list[Box], predictions: list[Box]) -> list[Match]:
    """IoUが閾値以上の1対1対応数を増加路で最大化する。"""
    candidates = []
    for target in targets:
        eligible = []
        for index, prediction in enumerate(predictions):
            iou = intersection_over_union(target, prediction)
            if iou >= IOU_THRESHOLD:
                eligible.append((index, iou))
        candidates.append(sorted(eligible, key=lambda item: (-item[1], item[0])))
    matches = {}

    def assign(target_index: int, visited: set[int]) -> bool:
        """既存の対応を付け替えて、枠を1件割り当てる。"""
        for prediction_index, iou in candidates[target_index]:
            if prediction_index in visited:
                continue
            visited.add(prediction_index)
            existing = matches.get(prediction_index)
            if existing is None or assign(existing.target_index, visited):
                matches[prediction_index] = Match(target_index, prediction_index, iou)
                return True
        return False

    for target_index in range(len(targets)):
        assign(target_index, set())
    return sorted(matches.values(), key=lambda match: match.target_index)


def label_kind(category: str, label: str) -> str:
    """予測名がカテゴリと整合するか、上位概念かを区別する。"""
    normalized = re.sub(r"[\s-]+", " ", label.casefold().strip())
    if normalized in GENERIC_LABELS:
        return "generic"
    if not CATEGORY_ALIASES[category]:
        return "not_scored"
    if normalized in CATEGORY_ALIASES[category].split("|"):
        return "category_compatible"
    return "other"


def summarize(records: list[dict], results: Sequence[MeasuredFrame], *, score_labels: bool = True) -> dict:
    """失敗フレーム込みのGT件数と、指定時のラベル名を集計する。

    Args:
        records: GT、予測、対応を持つフレーム
        results: 推論を完了したフレームの計測値
        score_labels: モデルが自発的に返したラベルを集計するか
    Returns: 位置、処理時間、メモリと対象時のラベル集計
    """
    label_counts = Counter()
    label_kinds = Counter()
    prediction_count = 0
    for record in records:
        frame = record["frame"]
        if frame is None:
            continue
        predictions = frame["detections"]
        prediction_count += len(predictions)
        if not score_labels:
            continue
        for match in record["matches"]:
            label = predictions[match["prediction_index"]]["label"]
            label_counts[label] += 1
            label_kinds[label_kind(record["category"], label)] += 1
    summary = {
        "frames": len(records),
        "valid_frames": len(results),
        "ground_truth_boxes": sum(len(record["targets"]) for record in records),
        "predicted_boxes_on_valid_frames": prediction_count,
        "matched_boxes": sum(len(record["matches"]) for record in records),
        "latency": warm_statistics(results) if results else None,
        "cuda_allocated_max_mib": max((result.cuda_allocated_peak_mib for result in results), default=None),
        "cuda_reserved_max_mib": max((result.cuda_reserved_peak_mib for result in results), default=None),
    }
    if score_labels:
        summary["matched_label_counts"] = dict(label_counts.most_common())
        summary["matched_label_kinds"] = dict(label_kinds)
    return summary


def save_contact_sheets(
    images: Path, output: Path, records: list[dict], title: str, prefix: str = "florence2-gmot40-categories",
    *, input_labels: bool = False,
) -> None:
    """各カテゴリの固定代表フレームにGTと予測を描いて保存する。

    Args:
        images: 元画像のルート
        output: PNGの保存先
        records: 予測とGTを含むフレーム記録
        title: 画像上部に表示するモデルとタスク
        prefix: 出力ファイル名の共通部分
        input_labels: 枠のラベルが検出時に入力した検索語か
    Returns: なし
    """
    from PIL import Image, ImageDraw, ImageFont

    representatives = [
        row for row in records if row["sequence"].endswith("-0") and row["quartile"] == 2
    ]
    midpoint = len(representatives) // 2
    width, height = 800, 460
    normal = ImageFont.load_default(size=18)
    small = ImageFont.load_default(size=14)
    for page, rows in enumerate((representatives[:midpoint], representatives[midpoint:]), start=1):
        canvas = Image.new("RGB", (width * 2, height * 3 + 84), "#101b27")
        draw = ImageDraw.Draw(canvas)
        draw.text((14, 10), f"{title} | GMOT-40 category samples | {page}/2", fill="white", font=normal)
        box_text = "predicted boxes and input search terms" if input_labels else "model predictions and labels"
        draw.text((14, 38), f"Green: tracking GT   Cyan: {box_text}", fill="white", font=normal)
        for index, row in enumerate(rows):
            x, y = index % 2 * width + 10, index // 2 * height + 70
            reference = row["image"]
            draw.text((x, y), f"{reference}    matched {len(row['matches'])}/{len(row['targets'])}", fill="white", font=normal)
            with Image.open(images / reference) as source:
                tile = source.convert("RGB")
            original_width, original_height = tile.size
            tile.thumbnail((width - 20, height - 28))
            tile_draw = ImageDraw.Draw(tile)
            for boxes, color in ((row["targets"], "#99ff61"), ((row["frame"] or {}).get("detections", []), "#59e5ff")):
                for entry in boxes:
                    left, top, right, bottom = entry["bbox_xyxy"]
                    frame = (
                        left * tile.width / original_width, top * tile.height / original_height,
                        right * tile.width / original_width, bottom * tile.height / original_height,
                    )
                    tile_draw.rectangle(frame, outline=color, width=2)
                    if "label" in entry:
                        label_x = max(0, min(frame[0], tile.width - tile_draw.textlength(entry["label"], font=small) - 4))
                        tile_draw.text((label_x, max(0, frame[1] - 15)), entry["label"], fill=color, font=small, stroke_width=1, stroke_fill="black")
            canvas.paste(tile, (x, y + 23))
        draw.text((14, canvas.height - 20), "Source: Bai et al., GMOT-40 (CVPR 2021), CC BY-NC-SA 4.0 | modified: scaled, boxes and captions added", fill="white", font=small)
        canvas.save(output / f"{prefix}-{page}.png")


def main() -> None:
    """全120フレームを常駐GPUで推論し、採点と代表画像を保存する。"""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--images", type=Path, required=True)
    parser.add_argument("--track-label-zip", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    variants = parser.add_mutually_exclusive_group()
    variants.add_argument("--fine-tuned", action="store_true", help="固定したFlorence-2-base-ftで計測する")
    variants.add_argument("--detection", action="store_true", help="固定した検出向け追加学習版で計測する")
    parser.add_argument("--local-model", type=Path, help="指定したモデルのローカルスナップショットを使う")
    args = parser.parse_args()
    if args.detection:
        model_id, revision = DetectionCheckpoint.MODEL, DetectionCheckpoint.REVISION
    elif args.fine_tuned:
        model_id, revision = FlorenceSetting.FINE_TUNED_MODEL, FlorenceSetting.FINE_TUNED_REVISION
    else:
        model_id, revision = FlorenceSetting.MODEL, FlorenceSetting.REVISION
    if args.local_model is not None and (not args.local_model.is_dir() or args.local_model.name != revision):
        parser.error(f"--local-model には固定リビジョン {revision} のスナップショットを指定してください")
    model_source = args.local_model if args.local_model is not None else model_id
    samples = load_samples(args.images, args.track_label_zip)
    args.output.mkdir(parents=True, exist_ok=True)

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
        model_source, revision=revision, local_files_only=args.local_model is not None,
        trust_remote_code=False, use_fast=False,
    )
    model = Florence2ForConditionalGeneration.from_pretrained(
        model_source, revision=revision, local_files_only=args.local_model is not None,
        dtype=torch.float16, use_safetensors=True,
    ).to("cuda").eval()
    torch.cuda.synchronize()
    settings = {
        "model": model_id,
        "revision": revision,
        "prompt": FlorenceSetting.PROMPT,
        "dtype": str(model.dtype),
        "torch": torch.__version__,
        "transformers": transformers.__version__,
        "gpu": torch.cuda.get_device_name(),
        "num_beams": BenchmarkDefault.NUM_BEAMS,
        "max_new_tokens": BenchmarkDefault.MAX_NEW_TOKENS,
        "num_warmup_frames": BenchmarkDefault.WARMUP_RUNS,
        "load_seconds": time.perf_counter() - load_started,
        "load_cuda_allocated_peak_mib": torch.cuda.max_memory_allocated() / BenchmarkDefault.BYTES_PER_MIB,
        "load_cuda_reserved_peak_mib": torch.cuda.max_memory_reserved() / BenchmarkDefault.BYTES_PER_MIB,
        "cpu_rss_after_load_mib": process.memory_info().rss / BenchmarkDefault.BYTES_PER_MIB,
        "track_label_sha256": LABEL_ARCHIVE_SHA256,
        "iou_threshold": IOU_THRESHOLD,
    }
    warmup_failures = []
    for attempt in range(BenchmarkDefault.WARMUP_RUNS):
        baseline = args.images / "stock-3" / "img1" / "000001.jpg"
        try:
            measure_frame(baseline, model, processor, BenchmarkDefault.MAX_NEW_TOKENS)
        except InvalidPrediction as error:
            warmup_failures.append({
                "attempt": attempt + 1,
                "reason": str(error),
                "generated_tokens": error.token_count,
            })
    settings["warmup_failures"] = warmup_failures

    records = []
    results_by_category = defaultdict(list)
    for sample in samples:
        frame = None
        failure = None
        matches = []
        started = time.perf_counter()
        try:
            frame = measure_frame(sample.path, model, processor, BenchmarkDefault.MAX_NEW_TOKENS)
        except InvalidPrediction as error:
            torch.cuda.synchronize()
            failure = {
                "reason": str(error),
                "raw_prediction": error.prediction,
                "generated_tokens": error.token_count,
                "elapsed_seconds": time.perf_counter() - started,
            }
        if frame is not None:
            matches = match_boxes(
                [target.bbox_xyxy for target in sample.targets],
                [detection.bbox_xyxy for detection in frame.detections],
            )
            results_by_category[sample.category].append(frame)
        records.append({
            "category": sample.category, "sequence": sample.sequence, "quartile": sample.quartile,
            "image": sample.path.relative_to(args.images).as_posix(),
            "targets": [asdict(target) for target in sample.targets],
            "frame": asdict(frame) if frame is not None else None,
            "failure": failure, "matches": [asdict(match) for match in matches],
        })
        if sample.sequence.endswith("-3") and sample.quartile == 3:
            print(f"{sample.category}: {len(results_by_category[sample.category])}/12 valid frames", flush=True)
    settings["cpu_rss_after_frames_mib"] = process.memory_info().rss / BenchmarkDefault.BYTES_PER_MIB
    by_category = {
        category: summarize([row for row in records if row["category"] == category], results_by_category[category])
        for category in CATEGORY_ALIASES
    }
    result = {
        "settings": settings, "by_category": by_category,
        "overall": summarize(records, [frame for frames in results_by_category.values() for frame in frames]),
    }
    for filename, payload in (("summary.json", result), ("frames.json", records)):
        (args.output / filename).write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    save_contact_sheets(args.images, args.output, records, f"{model_id.split('/')[-1]} {FlorenceSetting.PROMPT}")


if __name__ == "__main__":
    main()
