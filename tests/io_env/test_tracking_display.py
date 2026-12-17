"""最新の追跡結果を最新フレームへ描画する。"""

import json
from dataclasses import dataclass

import numpy as np
import pytest

from common.zenoh_results import ResultFormat
from io_env.tracking_display import TrackingDisplay


class Payload:
    """Zenoh payload のテスト代替。"""

    def __init__(self, value: bytes) -> None:
        """JSON バイト列を保持する。

        Args:
            value: JSON バイト列。
        Returns:
            なし。
        """
        self.value = value

    def to_bytes(self) -> bytes:
        """保持したバイト列を返す。

        Args:
            なし。
        Returns:
            JSON バイト列。
        """
        return self.value


@dataclass
class Sample:
    """結果 Sample のテスト代替。"""

    key_expr: str
    payload: Payload


class Subscriber:
    """テスト用 Sample を順番に返す。"""

    def __init__(self, samples: list[Sample]) -> None:
        """購読結果を設定する。

        Args:
            samples: 受信順の Sample。
        Returns:
            なし。
        """
        self.samples = samples

    def try_recv(self) -> Sample | None:
        """Sample があれば一つ返す。

        Args:
            なし。
        Returns:
            Sample または None。
        """
        return self.samples.pop(0) if self.samples else None


cases = [
    ("結果を最新フレームに描画", "video", [1, 1, 3, 3], True),
    ("異なるストリームを拒否", "other", [1, 1, 3, 3], False),
    ("画像外の座標を拒否", "video", [9, 1, 3, 3], False),
    ("非有限の座標を拒否", "video", [float("nan"), 1, 3, 3], False),
]


@pytest.mark.parametrize("case,camera,bbox,drawn", cases, ids=[case[0] for case in cases])
def test_draw_latest_tracking_result(case: str, camera: str, bbox: list, drawn: bool) -> None:
    """異なる元フレーム番号でも最新画像に安全な結果だけ描く。

    Args:
        case: ケース名。
        camera: 結果のカメラ ID。
        bbox: 結果の座標。
        drawn: 描画される場合 True。
    Returns:
        なし。
    """
    frame_key = "miohiki/io-env/annotated-frames/v1/io-env/video/session"
    result_key = f"{ResultFormat.PREFIX}/io-env/{camera}/session"
    payload = Payload(json.dumps({"key": frame_key, "frame_seq": 2, "event": "tracked", "bbox": bbox}).encode())
    display = TrackingDisplay(frame_key, Subscriber([Sample(result_key, payload)]))
    original = np.zeros((10, 10, 3), dtype=np.uint8)
    image = display.update(original)
    assert bool(image[1, 1, 1] == 255) == drawn, case
    assert np.all(original == 0), case


def test_keep_displaying_latest_frame_without_updates() -> None:
    """新しい結果が届かなくても最新画像へ保持中の BBOX を描画する。

    Args:
        なし。
    Returns:
        なし。
    """
    frame_key = "miohiki/io-env/annotated-frames/v1/io-env/video/session"
    key = f"{ResultFormat.PREFIX}/io-env/video/session"
    def_result = {"key": frame_key, "frame_seq": 3, "event": "tracked", "bbox": [1, 1, 3, 3]}
    old_result = {"key": frame_key, "frame_seq": 2, "event": "tracked", "bbox": [5, 5, 3, 3]}
    display = TrackingDisplay(frame_key, Subscriber([Sample(key, Payload(json.dumps(def_result).encode())), Sample(key, Payload(json.dumps(old_result).encode()))]))
    display.update(np.zeros((10, 10, 3), dtype=np.uint8))
    next_frame = np.full((10, 10, 3), 60, dtype=np.uint8)
    annotated = display.update(next_frame)
    assert display.latest is not None and display.latest.frame_seq == 3
    assert annotated[8, 8].tolist() == [60, 60, 60]
    assert annotated[1, 1].tolist() == [0, 255, 0]
    assert np.all(next_frame == 60)
