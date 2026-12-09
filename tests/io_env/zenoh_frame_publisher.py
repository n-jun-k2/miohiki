"""契約確認用JPEG SampleをZenoh peerへ1件送る。"""

from __future__ import annotations

import argparse
import json
import resource
import time
from enum import IntEnum

import cv2
import numpy as np

from io_env.annotated_publisher import PublishedFrame, UnknownSourceTime
from io_env.zenoh_publisher import FramePublisherSettings, ZenohFramePublisher


class PublisherSetting(IntEnum):
    """試験送信の固定値。"""

    FRAME_WIDTH_PX = 640
    FRAME_HEIGHT_PX = 480
    DEFAULT_FRAME_SEQUENCE = 0
    NANOSECONDS_PER_MILLISECOND = 1_000_000
    PERCENTILE_95 = 95
    PERCENTILE_SCALE = 100
    DEFAULT_KEEP_OPEN_SECONDS = 0
    DEFAULT_STARTUP_DELAY_SECONDS = 2


def parse_frame_sequences(sequence_text: str) -> list[int]:
    """カンマ区切り連番を整数listへ変換する。

    Args:
        sequence_text: 例 `0,2,2`。

    Returns:
        送信に使う連番。

    Raises:
        ValueError: 空または非整数の指定。
    """
    try:
        sequences = [int(value.strip()) for value in sequence_text.split(",")]
    except ValueError as error:
        raise ValueError("frame sequenceは整数をカンマ区切りで指定してください") from error
    if not sequences:
        raise ValueError("少なくとも1つのframe sequenceが必要です")
    if any(sequence < 0 for sequence in sequences):
        raise ValueError("frame sequenceは0以上にしてください")
    return sequences


def publish_sample(
    io_env_id: str,
    camera_id: str,
    listen_endpoint: str,
    connect_endpoint: str,
    frame_sequences: list[int],
    keep_open_seconds: int,
    startup_delay_seconds: int,
) -> None:
    """合成JPEGを指定sequenceでZenohへ送る。

    Args:
        io_env_id: Publisherの論理ID。
        camera_id: cameraの論理ID。
        listen_endpoint: Consumerから接続されるTCP endpoint。
        connect_endpoint: 既存peerへ接続するTCP endpoint。
        frame_sequences: 送信するsequence列。gap/duplicate試験にも使う。
        keep_open_seconds: 送信後、接続を維持する秒数。
        startup_delay_seconds: consumer接続を待つ秒数。

    Returns:
        なし。
    """
    settings = FramePublisherSettings(
        io_env_id=io_env_id,
        camera_id=camera_id,
        connect_endpoint=connect_endpoint,
        listen_endpoint=listen_endpoint,
    )
    image = np.zeros(
        (
            int(PublisherSetting.FRAME_HEIGHT_PX),
            int(PublisherSetting.FRAME_WIDTH_PX),
            3,
        ),
        dtype=np.uint8,
    )
    with ZenohFramePublisher(settings) as publisher:
        print(publisher.key, flush=True)
        time.sleep(startup_delay_seconds)
        encode_durations_ms: list[float] = []
        publish_durations_ms: list[float] = []
        process_start = time.process_time()
        wall_start = time.perf_counter()
        for sequence in frame_sequences:
            encode_start = time.perf_counter_ns()
            encoded, jpeg = cv2.imencode(".jpg", image)
            encode_durations_ms.append(
                (time.perf_counter_ns() - encode_start)
                / PublisherSetting.NANOSECONDS_PER_MILLISECOND
            )
            if not encoded:
                raise RuntimeError("合成画像をJPEGへ変換できません")
            jpeg_payload = jpeg.tobytes()
            frame = PublishedFrame(
                frame_seq=sequence,
                source_time=UnknownSourceTime(kind="unknown"),
                jpeg_payload=jpeg_payload,
                width_px=int(PublisherSetting.FRAME_WIDTH_PX),
                height_px=int(PublisherSetting.FRAME_HEIGHT_PX),
            )
            publish_start = time.perf_counter_ns()
            publisher.publish(frame)
            publish_durations_ms.append(
                (time.perf_counter_ns() - publish_start)
                / PublisherSetting.NANOSECONDS_PER_MILLISECOND
            )
        elapsed_seconds = time.perf_counter() - wall_start
        process_seconds = time.process_time() - process_start
        peak_rss_kib = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        sorted_durations = sorted(publish_durations_ms)
        p95_index = (
            len(sorted_durations) * PublisherSetting.PERCENTILE_95
            + PublisherSetting.PERCENTILE_SCALE
            - 1
        ) // PublisherSetting.PERCENTILE_SCALE - 1
        print(
            json.dumps(
                {
                    "sent_sample_count": len(frame_sequences),
                    "frame_sequences": frame_sequences,
                    "jpeg_payload_bytes": len(jpeg_payload),
                    "jpeg_encode_count": len(encode_durations_ms),
                    "jpeg_encode_mean_ms": sum(encode_durations_ms)
                    / len(encode_durations_ms),
                    "jpeg_encode_p95_ms": sorted(encode_durations_ms)[p95_index],
                    "publish_call_mean_ms": sum(publish_durations_ms)
                    / len(publish_durations_ms),
                    "publish_call_p95_ms": sorted_durations[p95_index],
                    "publish_call_max_ms": max(publish_durations_ms),
                    "elapsed_seconds": elapsed_seconds,
                    "process_cpu_seconds": process_seconds,
                    "peak_rss_kib": peak_rss_kib,
                    "note": "put API call duration; no delivery acknowledgment",
                }
            ),
            flush=True,
        )
        if keep_open_seconds > PublisherSetting.DEFAULT_KEEP_OPEN_SECONDS:
            time.sleep(keep_open_seconds)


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
    parser.add_argument("--connect-endpoint", default="")
    parser.add_argument(
        "--frame-sequences",
        default=str(PublisherSetting.DEFAULT_FRAME_SEQUENCE),
    )
    parser.add_argument(
        "--keep-open-seconds",
        type=int,
        default=PublisherSetting.DEFAULT_KEEP_OPEN_SECONDS,
    )
    parser.add_argument(
        "--startup-delay-seconds",
        type=int,
        default=PublisherSetting.DEFAULT_STARTUP_DELAY_SECONDS,
    )
    arguments = parser.parse_args()
    try:
        frame_sequences = parse_frame_sequences(arguments.frame_sequences)
    except ValueError as error:
        parser.error(str(error))
    publish_sample(
        arguments.io_env_id,
        arguments.camera_id,
        arguments.listen_endpoint,
        arguments.connect_endpoint,
        frame_sequences,
        arguments.keep_open_seconds,
        arguments.startup_delay_seconds,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
