"""Zenoh Sampleのpayloadとattachmentを独立プロセスで確認する。"""

from __future__ import annotations

import argparse
import json
import sys
import time
from enum import IntEnum

import zenoh


class ConsumerSetting(IntEnum):
    """受信テストの待機上限。"""

    TIMEOUT_SECONDS = 15
    EXPECTED_SAMPLE_COUNT = 1


def consume_one_sample(endpoint: str, key_expr: str) -> int:
    """指定keyの最初のSampleを読み、契約情報を表示する。

    Args:
        endpoint: connectするZenoh TCP endpoint。
        key_expr: subscribeするkey expression。

    Returns:
        成功時0、timeoutまたはpayload不正時1。
    """
    config = zenoh.Config()
    config.insert_json5("mode", '"peer"')
    config.insert_json5("scouting/multicast/enabled", "false")
    config.insert_json5("scouting/gossip/enabled", "false")
    config.insert_json5("transport/shared_memory/enabled", "false")
    config.insert_json5("connect/endpoints", json.dumps([endpoint]))
    received = False
    with zenoh.open(config) as session:
        with session.declare_subscriber(key_expr) as subscriber:
            deadline = time.monotonic() + ConsumerSetting.TIMEOUT_SECONDS
            while time.monotonic() < deadline:
                sample = subscriber.try_recv()
                if sample is None:
                    time.sleep(0.05)
                    continue
                attachment = sample.attachment
                if attachment is None:
                    print("Sampleにattachmentがありません", file=sys.stderr)
                    return 1
                metadata = json.loads(attachment.to_bytes())
                if not sample.payload.to_bytes().startswith(b"\xff\xd8"):
                    print("payloadがJPEGではありません", file=sys.stderr)
                    return 1
                print(
                    json.dumps(
                        {
                            "key": str(sample.key_expr),
                            "payload_bytes": len(sample.payload.to_bytes()),
                            "metadata": metadata,
                        },
                        ensure_ascii=False,
                    )
                )
                received = True
                break
    if not received:
        print("15秒以内にSampleを受信できませんでした", file=sys.stderr)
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
    parser.add_argument("--endpoint", required=True)
    parser.add_argument("--key", required=True)
    arguments = parser.parse_args()
    return consume_one_sample(arguments.endpoint, arguments.key)


if __name__ == "__main__":
    raise SystemExit(main())
