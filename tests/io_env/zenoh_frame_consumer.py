"""Zenoh Sampleのpayloadとattachmentを独立プロセスで確認する。"""

from __future__ import annotations

import argparse
import json
import sys
import time
from enum import IntEnum

import zenoh


class ConsumerSetting(IntEnum):
    """受信テストの既定待機上限と件数。"""

    TIMEOUT_SECONDS = 30
    DEFAULT_SAMPLE_COUNT = 1
    DEFAULT_MINIMUM_STREAM_COUNT = 1
    UINT64_MAX = (1 << 64) - 1


def summarize_samples(samples: list[dict[str, object]]) -> dict[str, object]:
    """受信metadataからstream別連番、重複、欠番を集計する。

    Args:
        samples: metadataを持つ受信Sample一覧。

    Returns:
        stream数、各streamの連番、重複連番、欠番rangeのsummary。
    """
    sequences_by_stream: dict[str, list[int]] = {}
    for sample in samples:
        metadata = sample["metadata"]
        if not isinstance(metadata, dict):
            continue
        stream_fields = ("io_env_id", "camera_id", "publisher_session_id")
        if any(field not in metadata for field in (*stream_fields, "frame_seq")):
            continue
        if (
            not isinstance(metadata["frame_seq"], int)
            or isinstance(metadata["frame_seq"], bool)
            or metadata["frame_seq"] < 0
            or metadata["frame_seq"] > ConsumerSetting.UINT64_MAX
        ):
            continue
        identity = "/".join(str(metadata[field]) for field in stream_fields)
        sequences = sequences_by_stream.setdefault(identity, [])
        sequences.append(int(metadata["frame_seq"]))

    streams: dict[str, dict[str, object]] = {}
    for identity, sequence_values in sequences_by_stream.items():
        unique_sequences = sorted(set(sequence_values))
        gaps: list[dict[str, int]] = []
        for previous_sequence, sequence in zip(
            unique_sequences, unique_sequences[1:]
        ):
            if sequence > previous_sequence + 1:
                gaps.append(
                    {
                        "from": previous_sequence + 1,
                        "to": sequence - 1,
                    }
                )
        streams[identity] = {
            "frame_sequences": sequence_values,
            "duplicate_sequences": sorted(
                {
                    value
                    for value in unique_sequences
                    if sequence_values.count(value) > 1
                }
            ),
            "missing_ranges": gaps,
        }
    return {"stream_count": len(streams), "streams": streams}


def consume_samples(
    endpoints: list[str],
    key_expr: str,
    *,
    sample_count: int,
    minimum_stream_count: int,
) -> int:
    """指定keyから複数Sampleを受信してstream別情報を表示する。

    Args:
        endpoints: connectする一つ以上のZenoh TCP endpoint。
        key_expr: subscribeするkey expression。
        sample_count: 待ち受けるSample数。
        minimum_stream_count: 成功に必要な異なるstream数。

    Returns:
        成功時0、timeoutまたはpayload不正時1。
    """
    config = zenoh.Config()
    config.insert_json5("mode", '"peer"')
    config.insert_json5("scouting/multicast/enabled", "false")
    config.insert_json5("scouting/gossip/enabled", "false")
    config.insert_json5("transport/shared_memory/enabled", "false")
    config.insert_json5("connect/endpoints", json.dumps(endpoints))
    received_samples: list[dict[str, object]] = []
    with zenoh.open(config) as session:
        with session.declare_subscriber(key_expr) as subscriber:
            deadline = time.monotonic() + ConsumerSetting.TIMEOUT_SECONDS
            while (
                time.monotonic() < deadline
                and len(received_samples) < sample_count
            ):
                sample = subscriber.try_recv()
                if sample is None:
                    time.sleep(0.05)
                    continue
                attachment = sample.attachment
                if attachment is None:
                    print("Sampleにattachmentがありません", file=sys.stderr)
                    return 1
                try:
                    metadata = json.loads(attachment.to_bytes())
                except (json.JSONDecodeError, UnicodeDecodeError) as error:
                    print(f"attachment JSONが不正です: {error}", file=sys.stderr)
                    return 1
                if not isinstance(metadata, dict):
                    print("attachment JSONはobjectではありません", file=sys.stderr)
                    return 1
                required_fields = (
                    "io_env_id",
                    "camera_id",
                    "publisher_session_id",
                    "frame_seq",
                )
                if any(field not in metadata for field in required_fields):
                    print("attachment metadataに必須fieldがありません", file=sys.stderr)
                    return 1
                if (
                    not isinstance(metadata["frame_seq"], int)
                    or isinstance(metadata["frame_seq"], bool)
                    or metadata["frame_seq"] < 0
                    or metadata["frame_seq"] > ConsumerSetting.UINT64_MAX
                ):
                    print("frame_seqは0以上の整数ではありません", file=sys.stderr)
                    return 1
                payload = sample.payload.to_bytes()
                if not payload.startswith(b"\xff\xd8"):
                    print("payloadがJPEGではありません", file=sys.stderr)
                    return 1
                key_parts = str(sample.key_expr).split("/")
                if len(key_parts) != 7 or tuple(key_parts[4:]) != (
                    metadata["io_env_id"],
                    metadata["camera_id"],
                    metadata["publisher_session_id"],
                ):
                    print("Zenoh keyとattachment identityが一致しません", file=sys.stderr)
                    return 1
                received_samples.append(
                    {
                        "key": str(sample.key_expr),
                        "payload_bytes": len(payload),
                        "metadata": metadata,
                    }
                )
    summary = summarize_samples(received_samples)
    summary["received_sample_count"] = len(received_samples)
    print(json.dumps(summary, ensure_ascii=False))
    if len(received_samples) < sample_count:
        print("待機時間内に必要なSampleを受信できませんでした", file=sys.stderr)
        return 1
    if int(summary["stream_count"]) < minimum_stream_count:
        print("受信stream数が最低条件を満たしません", file=sys.stderr)
        return 1
    return 0


def main() -> int:
    """CLI引数を解析してConsumerを実行する。

    Args:
        なし。

    Returns:
        consumerの終了コード。
    """
    parser = argparse.ArgumentParser()
    parser.add_argument("--endpoint", action="append", required=True)
    parser.add_argument("--key", required=True)
    parser.add_argument("--count", type=int, default=ConsumerSetting.DEFAULT_SAMPLE_COUNT)
    parser.add_argument(
        "--minimum-streams",
        type=int,
        default=ConsumerSetting.DEFAULT_MINIMUM_STREAM_COUNT,
    )
    arguments = parser.parse_args()
    if arguments.count <= 0 or arguments.minimum_streams <= 0:
        parser.error("--countと--minimum-streamsは正の整数にしてください")
    return consume_samples(
        arguments.endpoint,
        arguments.key,
        sample_count=arguments.count,
        minimum_stream_count=arguments.minimum_streams,
    )


if __name__ == "__main__":
    raise SystemExit(main())
