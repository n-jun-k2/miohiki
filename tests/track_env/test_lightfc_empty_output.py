"""空の初期 BBOX と Track_ENV の出力状態。"""

import json
from contextlib import nullcontext
from types import SimpleNamespace
from unittest.mock import Mock

import numpy as np
import pytest

from common.zenoh_frames import ReceivedFrame
from track_env.lightfc import __main__ as service


cases = [
    ("フレームが止まっても空配列を処理する", b"[]"),
    ("フレームが止まっても空ペイロードを処理する", b""),
    ("フレームが止まってもnullを処理する", b"null"),
]


@pytest.mark.parametrize("case,empty_payload", cases, ids=[case[0] for case in cases])
def test_empty_bbox_clears_output_without_new_frame(case: str, empty_payload: bytes, monkeypatch: pytest.MonkeyPatch) -> None:
    """空 BBOX が届けば次のフレームを待たず追跡結果を空にする。

    Args:
        case: ケース名。
        empty_payload: 空の初期 BBOX の形式。
        monkeypatch: Zenoh とモデルを差し替える fixture。
    Returns:
        なし。
    """
    frame_key = "miohiki/io-env/annotated-frames/v1/io-env/video/session"
    bbox_key = "miohiki/io-env/initial-bbox/v1/io-env/video/session"
    bbox = lambda values: SimpleNamespace(key_expr=bbox_key, payload=SimpleNamespace(to_bytes=lambda: json.dumps(values).encode()))
    frame_sample = SimpleNamespace(key_expr=frame_key, payload=SimpleNamespace(to_bytes=lambda: b"image"), attachment=None)
    frame_subscriber = Mock()
    frame_subscriber.try_recv.side_effect = [frame_sample, None]
    bbox_subscriber = Mock()
    empty = SimpleNamespace(key_expr=bbox_key, payload=SimpleNamespace(to_bytes=lambda: empty_payload))
    bbox_subscriber.try_recv.side_effect = [bbox([1, 1, 3, 3]), empty]
    session = Mock()
    session.declare_queryable.return_value = nullcontext()
    session.declare_subscriber.side_effect = [nullcontext(frame_subscriber), nullcontext(bbox_subscriber)]
    publisher = Mock()
    tracker = Mock()
    frame = ReceivedFrame(np.zeros((10, 10, 3), dtype=np.uint8), None, frame_key, 1)
    monkeypatch.setenv("INITIAL_BBOX_KEY", "miohiki/io-env/initial-bbox/v1")
    monkeypatch.setattr(service.sys, "argv", ["lightfc"])
    monkeypatch.setattr(service.zenoh, "open", lambda config: nullcontext(session))
    monkeypatch.setattr(service, "create_tracker", lambda checkpoint: tracker)
    monkeypatch.setattr(service, "ResultPublisher", lambda session, prefix: publisher)
    monkeypatch.setattr(service, "decode_sample", lambda key, payload, attachment, prefix: frame)
    monkeypatch.setattr(service.time, "sleep", Mock(side_effect=KeyboardInterrupt))
    assert service.main() == 0, case
    publisher.publish.assert_called_once()
    publisher.clear.assert_called_once()
    tracker.initialize.assert_called_once()
