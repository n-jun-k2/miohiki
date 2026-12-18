"""追跡結果の Zenoh SHM 配信。"""

import json
import sys
import time
from pathlib import Path

import pytest
import zenoh

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from common.zenoh_results import ResultFormat, ResultPublisher, ResultSetting, decode_result


cases = [("フレーム対応を保持してSHMから配信",)]


@pytest.mark.parametrize("case", cases, ids=[case[0] for case in cases])
def test_publish_tracking_result(case: str) -> None:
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
def test_reject_invalid_frame_key(case: str, key: str) -> None:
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


def test_keep_only_latest_tracking_result() -> None:
    """結果の受信キューが未処理の古い結果を上書きする。

    Args:
        なし。
    Returns:
        なし。
    """
    config = zenoh.Config()
    config.insert_json5("scouting/multicast/enabled", "false")
    with zenoh.open(config) as session:
        with session.declare_subscriber(
            f"{ResultFormat.PREFIX}/**", zenoh.handlers.RingChannel(ResultSetting.SUBSCRIBER_QUEUE_CAPACITY)
        ) as subscriber:
            publisher = ResultPublisher(session)
            for seq in range(3):
                publisher.publish({"key": "miohiki/io-env/annotated-frames/v1/io-env/video/session", "frame_seq": seq, "event": "tracked", "bbox": [1, 2, 3, 4]})
            sample = subscriber.recv()
            assert json.loads(sample.payload.to_bytes())["frame_seq"] == 2
            assert subscriber.try_recv() is None


def test_publish_custom_frame_key() -> None:
    """指定した画像キーに対応する結果を送受信する。

    Args:
        なし。
    Returns:
        なし。
    """
    config = zenoh.Config()
    config.insert_json5("scouting/multicast/enabled", "false")
    frame_key = "custom/frames/io-env/video/session"
    result = {"key": frame_key, "frame_seq": 1, "event": "tracked", "bbox": [1, 2, 3, 4]}
    with zenoh.open(config) as session:
        with session.declare_subscriber(f"{ResultFormat.PREFIX}/**") as subscriber:
            ResultPublisher(session, "custom/frames").publish(result)
            sample = subscriber.recv()
            assert decode_result(str(sample.key_expr), sample.payload.to_bytes(), frame_key, "custom/frames").frame_seq == 1


decode_cases = [
    ("フレーム番号の真偽値を拒否", {"frame_seq": True}),
    ("負の幅を拒否", {"bbox": [1, 2, -3, 4]}),
    ("無限座標を拒否", {"bbox": [1, 2, float("inf"), 4]}),
    ("不正なイベントを拒否", {"event": "other"}),
    ("異なる元フレームキーを拒否", {"key": "other"}),
]


@pytest.mark.parametrize("case,changes", decode_cases, ids=[case[0] for case in decode_cases])
def test_reject_invalid_result(case: str, changes: dict) -> None:
    """不正な追跡結果が描画側へ渡らないことを確認する。

    Args:
        case: ケース名。
        changes: 基準となる結果への変更点。
    Returns:
        なし。
    """
    frame_key = "miohiki/io-env/annotated-frames/v1/io-env/video/session"
    result_key = f"{ResultFormat.PREFIX}/io-env/video/session"
    result = {"key": frame_key, "frame_seq": 3, "event": "tracked", "bbox": [1, 2, 3, 4]}
    result.update(changes)
    with pytest.raises(ValueError):
        decode_result(result_key, json.dumps(result).encode(), frame_key)
