"""契約確認用JPEG SampleをZenoh peerへ1件送る。"""

from __future__ import annotations

import argparse
import time
from enum import IntEnum

from io_env.annotated_publisher import PublishedFrame, UnknownSourceTime
from io_env.zenoh_publisher import FramePublisherSettings, ZenohFramePublisher


class PublisherSetting(IntEnum):
    """Consumer起動を待つ秒数と検証画像寸法。"""

    PEER_DISCOVERY_DELAY_SECONDS = 2
    FRAME_WIDTH_PX = 640
    FRAME_HEIGHT_PX = 480


def publish_sample(
    io_env_id: str,
    camera_id: str,
    listen_endpoint: str,
) -> None:
    """検証用のJPEG signature payloadを1 Sample送る。

    Args:
        io_env_id: Publisherの論理ID。
        camera_id: cameraの論理ID。
        listen_endpoint: Consumerから接続されるTCP endpoint。

    Returns:
        なし。
    """
    settings = FramePublisherSettings(
        io_env_id=io_env_id,
        camera_id=camera_id,
        listen_endpoint=listen_endpoint,
    )
    frame = PublishedFrame(
        frame_seq=0,
        source_time=UnknownSourceTime(kind="unknown"),
        jpeg_payload=bytes.fromhex("ffd8ffd9"),
        width_px=int(PublisherSetting.FRAME_WIDTH_PX),
        height_px=int(PublisherSetting.FRAME_HEIGHT_PX),
    )
    with ZenohFramePublisher(settings) as publisher:
        print(publisher.key, flush=True)
        time.sleep(PublisherSetting.PEER_DISCOVERY_DELAY_SECONDS)
        publisher.publish(frame)
        print("検証用Sampleを送信しました", flush=True)


def main() -> int:
    """CLI引数を読み検証Sampleを送る。

    Args:
        なし。

    Returns:
        成功時0。
    """
    parser = argparse.ArgumentParser()
    parser.add_argument("--io-env-id", default="io-a")
    parser.add_argument("--camera-id", default="cam-1")
    parser.add_argument("--listen-endpoint", default="tcp/0.0.0.0:7447")
    arguments = parser.parse_args()
    publish_sample(
        arguments.io_env_id,
        arguments.camera_id,
        arguments.listen_endpoint,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
