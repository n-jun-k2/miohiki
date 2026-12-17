"""Zenoh フレームを受信して LightFC で追跡する起動処理。"""

import argparse
import json
import os
import sys

import zenoh

from .model import create_tracker
from .receiver import FrameTracker, WireFormat, decode_sample
from .result_publisher import ResultPublisher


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
    listen_endpoint = os.environ.get("ZENOH_LISTEN", "")
    if listen_endpoint:
        config.insert_json5("listen/endpoints", json.dumps([listen_endpoint]))
    frame_tracker = FrameTracker(create_tracker(args.checkpoint))
    count = 0
    with zenoh.open(config) as session:
        result_publisher = ResultPublisher(session)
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
                    result_publisher.publish(result)
                    print(json.dumps(result), flush=True)
            except KeyboardInterrupt:
                pass
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
