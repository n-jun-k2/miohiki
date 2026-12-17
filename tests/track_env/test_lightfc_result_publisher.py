"""追跡結果の Zenoh SHM 配信。"""

import json
import sys
import time
from pathlib import Path

import pytest
import zenoh

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src/track_env/lightfc"))
from result_publisher import ResultFormat, ResultPublisher


cases = [("フレーム対応を保持してSHMから配信",)]


@pytest.mark.parametrize("case", cases, ids=[case[0] for case in cases])
def test_追跡結果を配信(case: str) -> None:
    """実際の SHM と Zenoh セッションで結果を購読できる。

    Args:
        case: ケース名。
    Returns:
        なし。
    """
    config = zenoh.Config()
    config.insert_json5("scouting/multicast/enabled", "false")
    result = {"key": "miohiki/io-env/annotated-frames/v1/io-env/video/session", "frame_seq": 42, "event": "tracked", "bbox": [1.5, 2.0, 3.0, 4.0]}
    with zenoh.open(config) as session:
        with session.declare_subscriber(f"{ResultFormat.PREFIX}/**") as subscriber:
            publisher = ResultPublisher(session)
            publisher.publish(result)
            deadline = time.monotonic() + 5
            sample = subscriber.try_recv()
            while sample is None and time.monotonic() < deadline:
                time.sleep(0.01)
                sample = subscriber.try_recv()
            assert sample is not None, case
            assert str(sample.key_expr) == f"{ResultFormat.PREFIX}/io-env/video/session", case
            assert json.loads(sample.payload.to_bytes()) == result, case
            assert sample.payload.as_shm() is not None, case


invalid_cases = [("不正なキーを拒否", "other/stream"), ("不正なフレーム名前空間を拒否", "other/io-env/annotated-frames/v1/a/b/c")]


@pytest.mark.parametrize("case,key", invalid_cases, ids=[case[0] for case in invalid_cases])
def test_不正なフレームキー(case: str, key: str) -> None:
    """不正な入力元キーには結果を配信しない。

    Args:
        case: ケース名。
        key: 不正な元フレームキー。
    Returns:
        なし。
    """
    with zenoh.open(zenoh.Config()) as session:
        publisher = ResultPublisher(session)
        with pytest.raises(ValueError, match="フレームキー"):
            publisher.publish({"key": key})
