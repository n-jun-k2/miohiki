"""LightFC のフレーム受信とメタデータ検証。"""

import json
import sys
from pathlib import Path

import cv2
import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src/track_env/lightfc"))
from receiver import FrameTracker
from common.zenoh_frames import ReceivedFrame, decode_sample


cases = [
    ("同じSampleから画像とBBOXを取得", {}, True),
    ("初期BBOXがない", {"initial_bbox": None}, True),
    ("初期BBOXが画像外", {"initial_bbox": {"x_px": 9, "y_px": 0, "width_px": 2, "height_px": 2}}, False),
    ("フレーム番号が真偽値", {"frame_seq": True}, False),
    ("画像寸法が不一致", {"width_px": 11}, False),
    ("描画済み画像を拒否", {"overlay_profile": "bbox+track_id"}, False),
    ("異なる配信元を拒否", {"camera_id": "other"}, False),
    ("未対応schemaを拒否", {"schema_version": 2}, False),
]


@pytest.mark.parametrize("case,changes,valid", cases, ids=[case[0] for case in cases])
def test_validate_sample(case: str, changes: dict, valid: bool) -> None:
    """同一 Sample のフレームと初期 BBOX の整合を確認する。

    Args:
        case: ケース名。
        changes: メタデータの変更点。
        valid: 受信可能な場合 True。

    Returns:
        なし。
    """
    metadata = {"schema_version": 1, "io_env_id": "io-env", "camera_id": "video", "publisher_session_id": "session", "frame_seq": 3, "width_px": 10, "height_px": 8, "overlay_profile": "raw", "initial_bbox": {"x_px": 1, "y_px": 2, "width_px": 3, "height_px": 4}}
    metadata.update(changes)
    ok, jpeg = cv2.imencode(".jpg", np.zeros((8, 10, 3), dtype=np.uint8))
    assert ok, case
    key = "miohiki/io-env/annotated-frames/v1/io-env/video/session"
    if valid:
        frame = decode_sample(key, jpeg.tobytes(), json.dumps(metadata).encode())
        assert frame.bbox == (None if changes.get("initial_bbox", {}) is None else (1, 2, 3, 4)), case
        assert frame.frame_seq == 3 and frame.image.shape == (8, 10, 3), case
    else:
        with pytest.raises(ValueError):
            decode_sample(key, jpeg.tobytes(), json.dumps(metadata).encode())


class FakeTracker:
    """初期化と推論に渡された値を記録する追跡器。"""

    def __init__(self) -> None:
        """呼び出し記録を準備する。

        Args:
            なし。
        Returns:
            なし。
        """
        self.calls = []

    def initialize(self, image: np.ndarray, info: dict) -> None:
        """初期化引数を記録する。

        Args:
            image: RGB 画像。
            info: 初期 BBOX。
        Returns:
            なし。
        """
        self.calls.append(("initialize", image.copy(), info))

    def track(self, image: np.ndarray) -> dict:
        """追跡引数を記録して結果を返す。

        Args:
            image: RGB 画像。
        Returns:
            推定 BBOX。
        """
        self.calls.append(("track", image.copy()))
        return {"target_bbox": [2, 3, 4, 5]}


tracking_cases = [("初期化後の追跡と重複拒否", "stream", 8)]


@pytest.mark.parametrize("case,key,seq", tracking_cases, ids=[case[0] for case in tracking_cases])
def test_tracking_received_frames(case: str, key: str, seq: int) -> None:
    """初期化・RGB 変換・対応付け・古いデータの拒否を確認する。

    Args:
        case: ケース名。
        key: 配信元のキー。
        seq: 初期フレーム番号。
    Returns:
        なし。
    """
    tracker = FakeTracker()
    processor = FrameTracker(tracker)
    image = np.full((8, 10, 3), [1, 2, 3], dtype=np.uint8)
    first = ReceivedFrame(image, (1, 2, 3, 4), key, seq)
    assert processor.process(first) is None, case
    assert tracker.calls == [], case
    assert processor.process(first, (1, 2, 3, 4)) == {"key": key, "frame_seq": seq, "event": "initialized", "bbox": [1, 2, 3, 4]}, case
    assert tracker.calls[0][1][0, 0].tolist() == [3, 2, 1], case
    assert tracker.calls[0][2] == {"init_bbox": [1, 2, 3, 4]}, case
    assert processor.process(first) is None, case
    assert processor.process(ReceivedFrame(image, first.bbox, "other", seq + 1)) is None, case
    result = processor.process(ReceivedFrame(image, first.bbox, key, seq + 1))
    assert result == {"key": key, "frame_seq": seq + 1, "event": "tracked", "bbox": [2, 3, 4, 5]}, case
    assert [call[0] for call in tracker.calls] == ["initialize", "track"], case
    processor.reset()
    assert processor.process(ReceivedFrame(image, first.bbox, key, seq + 2)) is None, case
    assert [call[0] for call in tracker.calls] == ["initialize", "track"], case
    assert processor.process(ReceivedFrame(image, first.bbox, key, seq + 3), (1, 2, 3, 4))["event"] == "initialized", case


def test_decode_custom_frame_key() -> None:
    """指定された接頭辞でフレームの識別子を検証する。

    Args:
        なし。
    Returns:
        なし。
    """
    metadata = {"schema_version": 1, "io_env_id": "io-env", "camera_id": "video", "publisher_session_id": "session", "frame_seq": 3, "width_px": 10, "height_px": 8, "overlay_profile": "raw"}
    ok, jpeg = cv2.imencode(".jpg", np.zeros((8, 10, 3), dtype=np.uint8))
    assert ok
    key = "custom/frames/io-env/video/session"
    assert decode_sample(key, jpeg.tobytes(), json.dumps(metadata).encode(), "custom/frames").stream_key == key
    with pytest.raises(ValueError):
        decode_sample(key, jpeg.tobytes(), json.dumps(metadata).encode())
