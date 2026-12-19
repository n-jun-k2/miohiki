"""追跡結果が空の場合を含む IO_ENV の描画。"""

import numpy as np
import pytest

from common.zenoh_results import TrackingResult
from io_env.tracking_display import TrackingDisplay


class Reader:
    """テスト用の現在値。"""

    def __init__(self, result: TrackingResult | None) -> None:
        """現在値を設定する。

        Args:
            result: 現在の追跡結果。
        Returns:
            なし。
        """
        self.result = result

    def latest(self) -> TrackingResult | None:
        """現在値を返す。

        Args:
            なし。
        Returns:
            追跡結果または None。
        """
        return self.result


cases = [
    ("結果がある場合は描画", (1, 1, 3, 3), True),
    ("画像外の結果は描画しない", (9, 1, 3, 3), False),
    ("結果が空の場合は描画しない", None, False),
]


@pytest.mark.parametrize("case,bbox,drawn", cases, ids=[case[0] for case in cases])
def test_draw_current_result(case: str, bbox: tuple[int, int, int, int] | None, drawn: bool) -> None:
    """現在の結果だけをフレームに描画する。

    Args:
        case: ケース名。
        bbox: 現在の座標、または空。
        drawn: 描画される場合 True。
    Returns:
        なし。
    """
    frame_key = "miohiki/io-env/annotated-frames/v1/io-env/video/session"
    result = TrackingResult(frame_key, 2, bbox) if bbox is not None else None
    display = TrackingDisplay(frame_key, Reader(result))
    original = np.zeros((10, 10, 3), dtype=np.uint8)
    image = display.update(original)
    assert bool(image[1, 1, 1] == 255) == drawn, case
    assert np.all(original == 0), case


clear_cases = [("一度描画した後に空になれば描画しない",)]


@pytest.mark.parametrize("case", clear_cases, ids=[case[0] for case in clear_cases])
def test_empty_result_removes_display(case: str) -> None:
    """保持済み結果が空になった次のフレームでは描画しない。

    Args:
        case: ケース名。
    Returns:
        なし。
    """
    key = "miohiki/io-env/annotated-frames/v1/io-env/video/session"
    reader = Reader(TrackingResult(key, 3, (1, 1, 3, 3)))
    display = TrackingDisplay(key, reader)
    frame = np.zeros((10, 10, 3), dtype=np.uint8)
    assert display.update(frame)[1, 1, 1] == 255, case
    reader.result = None
    assert np.array_equal(display.update(frame), frame), case
