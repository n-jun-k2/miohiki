"""LightFC-vit の推論を動画の先頭から確認するサンプル。"""

import argparse
import json
import math
from enum import IntEnum
from pathlib import Path

import cv2
import lib
import torch
from lib.train.admin.local import EnvironmentSettings
from lib.train.admin.settings import Settings
from lib.train.admin.stats import AverageMeter, StatValue
from lib.test.tracker.lightfc import lightFC
from lib.test.utils import TrackerParams
from lib.utils.load import load_yaml


class Drawing(IntEnum):
    """出力動画の BBOX の描画設定。"""

    GREEN = 255
    ZERO = 0
    THICKNESS = 3


def main() -> None:
    """動画の先頭フレームで初期化し、以降の推論結果を表示する。

    Args:
        なし
    Returns:
        なし
    """
    parser = argparse.ArgumentParser(description="LightFC-vit の動画追跡を確認します。")
    parser.add_argument("--video", required=True, help="コンテナ内の動画パス")
    parser.add_argument("--checkpoint", required=True, help="公式 LightFC-vit の重み")
    parser.add_argument("--bbox", nargs=4, required=True, type=int, metavar=("X", "Y", "W", "H"))
    parser.add_argument("--output", required=True, help="BBOX を描画した MP4 の保存先")
    args = parser.parse_args()
    if not torch.cuda.is_available():
        raise RuntimeError("CUDA GPU を利用できません")
    if not Path(args.checkpoint).is_file():
        raise FileNotFoundError(f"重みが見つかりません: {args.checkpoint}")
    output_path = Path(args.output)
    if output_path.exists():
        raise FileExistsError(f"出力先が既に存在します: {output_path}")
    if output_path.suffix.lower() != ".mp4":
        raise ValueError("出力先の拡張子は .mp4 にしてください")

    capture = cv2.VideoCapture(args.video)
    writer = None
    try:
        ok, frame = capture.read()
        if not ok:
            raise ValueError(f"動画の先頭フレームを読み取れません: {args.video}")
        x, y, width, height = args.bbox
        frame_height, frame_width = frame.shape[:2]
        fps = capture.get(cv2.CAP_PROP_FPS)
        if not math.isfinite(fps) or fps <= 0:
            raise ValueError("動画の FPS を取得できません")
        if x < 0 or y < 0 or width <= 0 or height <= 0 or x + width > frame_width or y + height > frame_height:
            raise ValueError("初期 BBOX は画像内の正の幅・高さで指定してください")
        lightfc_root = Path(lib.__file__).resolve().parent.parent
        cfg = load_yaml(str(lightfc_root / "experiments/lightfc/baseline_v1_release_backbone_tinyvit.yaml"))
        params = TrackerParams()
        params.cfg = cfg
        params.checkpoint = args.checkpoint
        params.template_factor = cfg.TEST.TEMPLATE_FACTOR
        params.template_size = cfg.TEST.TEMPLATE_SIZE
        params.search_factor = cfg.TEST.SEARCH_FACTOR
        params.search_size = cfg.TEST.SEARCH_SIZE
        with torch.serialization.safe_globals([AverageMeter, StatValue, Settings, EnvironmentSettings]):
            tracker = lightFC(params, dataset_name=None)
        tracker.initialize(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB), {"init_bbox": args.bbox})
        writer = cv2.VideoWriter(str(output_path), cv2.VideoWriter_fourcc(*"mp4v"), fps, (frame_width, frame_height))
        if not writer.isOpened():
            raise RuntimeError(f"出力動画を作成できません: {output_path}")
        cv2.rectangle(frame, (x, y), (x + width, y + height), (Drawing.ZERO, Drawing.GREEN, Drawing.ZERO), Drawing.THICKNESS)
        writer.write(frame)
        frame_index = 0
        print(json.dumps({"frame": frame_index, "bbox": args.bbox}), flush=True)
        while True:
            ok, frame = capture.read()
            if not ok:
                break
            frame_index += 1
            result = tracker.track(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
            bbox = result["target_bbox"]
            x, y, width, height = bbox
            cv2.rectangle(frame, (round(x), round(y)), (round(x + width), round(y + height)), (Drawing.ZERO, Drawing.GREEN, Drawing.ZERO), Drawing.THICKNESS)
            writer.write(frame)
            print(json.dumps({"frame": frame_index, "bbox": bbox}), flush=True)
        if frame_index == 0:
            raise ValueError("追跡対象の2フレーム目を読み取れません")
    finally:
        if writer is not None:
            writer.release()
        capture.release()


if __name__ == "__main__":
    main()
