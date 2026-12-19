"""Zenoh 問い合わせによる追跡結果の現在値。"""

import pytest
import zenoh
import json
from types import SimpleNamespace
from unittest.mock import Mock

from common.zenoh_results import ResultFormat, ResultPublisher
from io_env.tracking_results import TrackingResultReader


cases = [("出力の更新と消去を次の問い合わせに反映",)]


@pytest.mark.parametrize("case", cases, ids=[case[0] for case in cases])
def test_query_current_tracking_result(case: str) -> None:
    """SHM の出力が空になると読み手の現在値も空になる。

    Args:
        case: ケース名。
    Returns:
        なし。
    """
    config = zenoh.Config()
    config.insert_json5("scouting/multicast/enabled", "false")
    frame_key = "miohiki/io-env/annotated-frames/v1/io-env/video/session"
    result = {"key": frame_key, "frame_seq": 3, "event": "tracked", "bbox": [1, 2, 3, 4]}
    with zenoh.open(config) as session:
        publisher = ResultPublisher(session)
        with session.declare_queryable(f"{ResultFormat.PREFIX}/**", publisher.reply, complete=True):
            reader = TrackingResultReader(frame_key, lambda key, timeout: session.get(key, timeout=timeout))
            reader.poll()
            assert reader.latest() is None, case
            publisher.publish(result)
            reader.poll()
            assert reader.latest() is not None, case
            assert reader.latest().frame_seq == 3, case
            publisher.clear()
            reader.poll()
            assert reader.latest() is None, case


failure_cases = [("問い合わせが失敗した場合は古い結果を保持しない",)]


@pytest.mark.parametrize("case", failure_cases, ids=[case[0] for case in failure_cases])
def test_query_failure_clears_previous_result(case: str) -> None:
    """問い合わせ失敗後に最後の結果を表示し続けない。

    Args:
        case: ケース名。
    Returns:
        なし。
    """
    frame_key = "miohiki/io-env/annotated-frames/v1/io-env/video/session"
    result = {"key": frame_key, "frame_seq": 3, "event": "tracked", "bbox": [1, 2, 3, 4]}
    sample = SimpleNamespace(key_expr=f"{ResultFormat.PREFIX}/io-env/video/session", payload=SimpleNamespace(to_bytes=lambda: json.dumps(result).encode()))
    query = Mock(side_effect=[[SimpleNamespace(ok=sample)], ValueError("通信失敗")])
    reader = TrackingResultReader(frame_key, query)
    reader.poll()
    assert reader.latest() is not None, case
    reader.poll()
    assert reader.latest() is None, case
