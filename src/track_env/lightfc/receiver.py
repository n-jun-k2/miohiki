"""IO_ENV の Zenoh Sample からフレームと初期 BBOX を読み取る。"""

from __future__ import annotations

import argparse
import json
import os
import sys
from dataclasses import dataclass
from enum import IntEnum, StrEnum
from typing import Protocol

import cv2
import numpy as np
import zenoh


class WireFormat(StrEnum):
    """IO_ENV が配信するフレームの形式。"""

    PREFIX = "miohiki/io-env/annotated-frames/v1"
    RAW = "raw"
    CHECKPOINT = "/opt/LightFC/checkpoints/output/checkpoints/train/lightfc/baseline_v1_release_backbone_tinyvit/lightfc_ep0400.pth.tar"


class WireLimit(IntEnum):
    """フレームメタデータの制限。"""

    SCHEMA_VERSION = 1
    UINT64_MAX = (1 << 64) - 1


@dataclass(frozen=True)
class ReceivedFrame:
    """同一 Sample の復号画像、固定 BBOX とフレーム識別情報。"""

    image: np.ndarray
    bbox: tuple[int, int, int, int]
    stream_key: str
    frame_seq: int


class Tracker(Protocol):
    """受信フレームの初期化と追跡に必要な操作。"""

    def initialize(self, image: np.ndarray, info: dict) -> object:
        """初期フレームと座標を渡す。

        Args:
            image: RGB 画像。
            info: 初期 BBOX を含む情報。
        Returns:
            追跡器の初期化結果。
        """
        ...

    def track(self, image: np.ndarray) -> dict:
        """フレームを追跡する。

        Args:
            image: RGB 画像。
        Returns:
            target_bbox を含む追跡結果。
        """
        ...


class FrameTracker:
    """一つの配信ストリームを順序を保って追跡する。"""

    def __init__(self, tracker: Tracker) -> None:
        """追跡器を保持する。

        Args:
            tracker: 初期化前の追跡器。
        Returns:
            なし。
        """
        self.tracker = tracker
        self.stream_key: str | None = None
        self.last_seq: int | None = None

    def process(self, frame: ReceivedFrame) -> dict | None:
        """最初の受信フレームで初期化し、後続フレームを追跡する。

        Args:
            frame: 同一 Sample から復号したフレームと BBOX。
        Returns:
            対応するキー・番号・BBOX、または別ストリームや重複時は None。
        """
        if self.stream_key is not None and frame.stream_key != self.stream_key:
            return None
        if self.last_seq is not None and frame.frame_seq <= self.last_seq:
            return None
        image = cv2.cvtColor(frame.image, cv2.COLOR_BGR2RGB)
        if self.stream_key is None:
            self.tracker.initialize(image, {"init_bbox": list(frame.bbox)})
            bbox = list(frame.bbox)
            event = "initialized"
        else:
            bbox = self.tracker.track(image)["target_bbox"]
            event = "tracked"
        self.stream_key = frame.stream_key
        self.last_seq = frame.frame_seq
        return {"key": frame.stream_key, "frame_seq": frame.frame_seq, "event": event, "bbox": bbox}


def decode_sample(key: str, payload: bytes, attachment: bytes | None) -> ReceivedFrame:
    """受信 Sample の画像と対応する初期座標を検証する。

    Args:
        key: 配信元を含む Zenoh キー。
        payload: JPEG のバイト列。
        attachment: 同一 Sample の JSON メタデータ。

    Returns:
        復号済み画像と、そのフレームに対応する初期 BBOX・識別情報。

    Raises:
        ValueError: データが不正、BBOX が欠落、または画像と矛盾する場合。
    """
    try:
        metadata = json.loads(attachment) if attachment is not None else None
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise ValueError("attachment が JSON ではありません") from error
    if not isinstance(metadata, dict):
        raise ValueError("attachment は JSON object で指定してください")
    parts = key.split("/")
    identities = (metadata.get("io_env_id"), metadata.get("camera_id"), metadata.get("publisher_session_id"))
    if len(parts) != 7 or "/".join(parts[:4]) != WireFormat.PREFIX or tuple(parts[4:]) != identities:
        raise ValueError("Zenoh key とフレームの識別情報が一致しません")
    if type(metadata.get("schema_version")) is not int or metadata["schema_version"] != WireLimit.SCHEMA_VERSION:
        raise ValueError("未対応の schema_version です")
    if metadata.get("overlay_profile") != WireFormat.RAW:
        raise ValueError("未描画フレームではありません")
    seq = metadata.get("frame_seq")
    if type(seq) is not int or not 0 <= seq <= WireLimit.UINT64_MAX:
        raise ValueError("frame_seq が不正です")
    bbox_data = metadata.get("initial_bbox")
    if not isinstance(bbox_data, dict):
        raise ValueError("初期 BBOX がありません")
    values = tuple(bbox_data.get(name) for name in ("x_px", "y_px", "width_px", "height_px"))
    if any(type(value) is not int for value in values):
        raise ValueError("初期 BBOX は整数で指定してください")
    x, y, width, height = values
    if not payload:
        raise ValueError("画像 payload が空です")
    image = cv2.imdecode(np.frombuffer(payload, dtype=np.uint8), cv2.IMREAD_COLOR)
    if image is None:
        raise ValueError("JPEG を復号できません")
    image_height, image_width = image.shape[:2]
    if type(metadata.get("width_px")) is not int or type(metadata.get("height_px")) is not int or (image_width, image_height) != (metadata["width_px"], metadata["height_px"]):
        raise ValueError("画像の寸法とメタデータが一致しません")
    if x < 0 or y < 0 or width <= 0 or height <= 0 or x + width > image_width or y + height > image_height:
        raise ValueError("初期 BBOX が画像の範囲外です")
    return ReceivedFrame(image, (x, y, width, height), key, seq)


def main() -> int:
    """指定 endpoint からフレームを購読し、受信情報を表示する。

    Args:
        なし。

    Returns:
        指定件数を受信、または割り込みで終了した場合は 0。
    """
    parser = argparse.ArgumentParser(description="IO_ENV のフレームと初期 BBOX を受信します。")
    parser.add_argument("--endpoint", default=os.environ.get("ZENOH_CONNECT", "tcp/io-env:7447"))
    parser.add_argument("--key", default=f"{WireFormat.PREFIX}/**")
    parser.add_argument("--count", type=int, default=None, help="受信後に終了する件数。省略時は継続")
    parser.add_argument("--checkpoint", default=WireFormat.CHECKPOINT, help="公式 LightFC-vit の重み")
    args = parser.parse_args()
    if not args.endpoint or (args.count is not None and args.count <= 0):
        parser.error("endpoint は必須、count は正の整数です")
    config = zenoh.Config()
    config.insert_json5("mode", '"peer"')
    config.insert_json5("scouting/multicast/enabled", "false")
    config.insert_json5("scouting/gossip/enabled", "false")
    config.insert_json5("transport/shared_memory/enabled", "true")
    config.insert_json5("transport/shared_memory/transport_optimization/enabled", "true")
    config.insert_json5("connect/endpoints", json.dumps([args.endpoint]))
    from model import create_tracker

    frame_tracker = FrameTracker(create_tracker(args.checkpoint))
    count = 0
    with zenoh.open(config) as session:
        with session.declare_subscriber(args.key) as subscriber:
            print("Zenoh subscriber ready", file=sys.stderr, flush=True)
            try:
                while args.count is None or count < args.count:
                    sample = subscriber.recv()
                    attachment = sample.attachment.to_bytes() if sample.attachment is not None else None
                    try:
                        frame = decode_sample(str(sample.key_expr), sample.payload.to_bytes(), attachment)
                    except ValueError as error:
                        print(f"不正な Sample を破棄しました: {error}", file=sys.stderr, flush=True)
                        continue
                    result = frame_tracker.process(frame)
                    if result is None:
                        print("別ストリームまたは古いフレームを破棄しました", file=sys.stderr, flush=True)
                        continue
                    count += 1
                    print(json.dumps(result), flush=True)
            except KeyboardInterrupt:
                pass
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
