"""LightFC-vit の推論を動画の先頭から確認するサンプル。"""

import argparse
import json
from pathlib import Path

import cv2
import lib
import torch
from lib.test.tracker.lightfc import lightFC
from lib.test.utils import TrackerParams
from lib.utils.load import load_yaml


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
    args = parser.parse_args()
    if not torch.cuda.is_available():
        raise RuntimeError("CUDA GPU を利用できません")
    if not Path(args.checkpoint).is_file():
        raise FileNotFoundError(f"重みが見つかりません: {args.checkpoint}")

    capture = cv2.VideoCapture(args.video)
    try:
        ok, frame = capture.read()
        if not ok:
            raise ValueError(f"動画の先頭フレームを読み取れません: {args.video}")
        x, y, width, height = args.bbox
        frame_height, frame_width = frame.shape[:2]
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
        tracker = lightFC(params, dataset_name=None)
        tracker.initialize(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB), {"init_bbox": args.bbox})
        frame_index = 0
        print(json.dumps({"frame": frame_index, "bbox": args.bbox}), flush=True)
        while True:
            ok, frame = capture.read()
            if not ok:
                break
            frame_index += 1
            result = tracker.track(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
            print(json.dumps({"frame": frame_index, "bbox": result["target_bbox"]}), flush=True)
        if frame_index == 0:
            raise ValueError("追跡対象の2フレーム目を読み取れません")
    finally:
        capture.release()


if __name__ == "__main__":
    main()
