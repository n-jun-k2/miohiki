"""LightFC のフレーム受信とメタデータ検証。"""

import json
import sys
from pathlib import Path

import cv2
import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src/track_env/lightfc"))
from receiver import decode_sample


cases = [
    ("同じSampleから画像とBBOXを取得", {}, True),
    ("初期BBOXがない", {"initial_bbox": None}, False),
    ("初期BBOXが画像外", {"initial_bbox": {"x_px": 9, "y_px": 0, "width_px": 2, "height_px": 2}}, False),
    ("フレーム番号が真偽値", {"frame_seq": True}, False),
    ("画像寸法が不一致", {"width_px": 11}, False),
    ("描画済み画像を拒否", {"overlay_profile": "bbox+track_id"}, False),
    ("異なる配信元を拒否", {"camera_id": "other"}, False),
    ("未対応schemaを拒否", {"schema_version": 2}, False),
]


@pytest.mark.parametrize("case,changes,valid", cases, ids=[case[0] for case in cases])
def test_sampleの検証(case: str, changes: dict, valid: bool) -> None:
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
        assert frame.bbox == (1, 2, 3, 4), case
        assert frame.frame_seq == 3 and frame.image.shape == (8, 10, 3), case
    else:
        with pytest.raises(ValueError):
            decode_sample(key, jpeg.tobytes(), json.dumps(metadata).encode())
