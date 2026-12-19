"""Zenoh フレームを受信して LightFC で追跡する起動処理。"""

import argparse
import json
import os
import sys
import time
from contextlib import ExitStack
from enum import IntEnum, StrEnum

import zenoh

from .model import create_tracker
from common.zenoh_enums import AnnotatedFrameKey
from common.zenoh_frames import decode_sample
from common.zenoh_results import ResultFormat, ResultPublisher
from common.zenoh_config import make_config
from .receiver import FrameTracker


class TrackerSetting(StrEnum):
    """LightFC のモデル設定。"""

    CHECKPOINT = "/opt/LightFC/checkpoints/output/checkpoints/train/lightfc/baseline_v1_release_backbone_tinyvit/lightfc_ep0400.pth.tar"


class ReceiverTiming(IntEnum):
    """受信待機の間隔。"""

    IDLE_MILLISECONDS = 10
    MILLISECONDS_PER_SECOND = 1000


def main() -> int:
    """指定 endpoint からフレームを購読し、受信情報を表示する。

    Args:
        なし。

    Returns:
        指定件数を受信、または割り込みで終了した場合は 0。
    """
    parser = argparse.ArgumentParser(description="IO_ENV のフレームと初期 BBOX を受信します。")
    parser.add_argument("--endpoint", default=os.environ.get("ZENOH_CONNECT", "tcp/io-env:7447"))
    frame_prefix = os.environ.get("FRAME_KEY", AnnotatedFrameKey.PREFIX)
    parser.add_argument("--key", default=f"{frame_prefix}/**")
    bbox_prefix = os.environ.get("INITIAL_BBOX_KEY", "")
    parser.add_argument("--bbox-key", default=f"{bbox_prefix}/**" if bbox_prefix else "", help="初期 BBOX の Zenoh キー式。未指定時は初期化を待機")
    parser.add_argument("--count", type=int, default=None, help="受信後に終了する件数。省略時は継続")
    parser.add_argument("--checkpoint", default=TrackerSetting.CHECKPOINT, help="公式 LightFC-vit の重み")
    args = parser.parse_args()
    if not args.endpoint or (args.count is not None and args.count <= 0):
        parser.error("endpoint は必須、count は正の整数です")
    listen_endpoint = os.environ.get("ZENOH_LISTEN", "")
    config = make_config(connect_endpoint=args.endpoint, listen_endpoint=listen_endpoint)
    frame_tracker = FrameTracker(create_tracker(args.checkpoint))
    count = 0
    with zenoh.open(config) as session:
        result_publisher = ResultPublisher(session, frame_prefix)
        with ExitStack() as stack:
            stack.enter_context(session.declare_queryable(f"{ResultFormat.PREFIX}/**", result_publisher.reply, complete=True))
            subscriber = stack.enter_context(session.declare_subscriber(args.key, zenoh.handlers.RingChannel(1)))
            bbox_subscriber = stack.enter_context(session.declare_subscriber(args.bbox_key, zenoh.handlers.RingChannel(1))) if args.bbox_key else None
            bbox_by_stream = {}
            print("Zenoh subscriber ready", file=sys.stderr, flush=True)
            try:
                while args.count is None or count < args.count:
                    if bbox_subscriber is not None:
                        bbox_sample = bbox_subscriber.try_recv()
                        if bbox_sample is not None:
                            bbox_key = str(bbox_sample.key_expr)
                            stream_id = "/".join(bbox_key.split("/")[-3:])
                            try:
                                payload = bbox_sample.payload.to_bytes()
                                values = json.loads(payload) if payload.strip() else None
                                if values in (None, []):
                                    bbox_by_stream.pop(stream_id, None)
                                    if frame_tracker.stream_key is not None and "/".join(frame_tracker.stream_key.split("/")[-3:]) == stream_id:
                                        result_publisher.clear()
                                        frame_tracker.reset()
                                elif isinstance(values, list) and len(values) == 4 and all(type(value) is int for value in values):
                                    bbox_by_stream[stream_id] = tuple(values)
                                else:
                                    raise ValueError("初期 BBOX は整数4要素の配列です")
                            except (ValueError, UnicodeDecodeError) as error:
                                bbox_by_stream.pop(stream_id, None)
                                print(f"不正な初期 BBOX を破棄しました: {error}", file=sys.stderr, flush=True)
                    sample = subscriber.try_recv()
                    if sample is None:
                        time.sleep(ReceiverTiming.IDLE_MILLISECONDS / ReceiverTiming.MILLISECONDS_PER_SECOND)
                        continue
                    attachment = sample.attachment.to_bytes() if sample.attachment is not None else None
                    try:
                        frame = decode_sample(str(sample.key_expr), sample.payload.to_bytes(), attachment, frame_prefix)
                    except ValueError as error:
                        print(f"不正な Sample を破棄しました: {error}", file=sys.stderr, flush=True)
                        continue
                    initial_bbox = bbox_by_stream.get("/".join(frame.stream_key.split("/")[-3:]))
                    if initial_bbox is None and (frame_tracker.stream_key is None or frame_tracker.stream_key == frame.stream_key):
                        frame_tracker.reset()
                        result_publisher.clear()
                        continue
                    try:
                        result = frame_tracker.process(frame, initial_bbox)
                    except ValueError as error:
                        print(f"不正な初期 BBOX を破棄しました: {error}", file=sys.stderr, flush=True)
                        continue
                    if result is None:
                        print("別ストリームまたは古いフレームを破棄しました", file=sys.stderr, flush=True)
                        continue
                    count += 1
                    result_publisher.publish(result)
                    print(json.dumps(result), flush=True)
            except KeyboardInterrupt:
                pass
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
