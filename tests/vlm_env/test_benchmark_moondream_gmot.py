"""Moondreamの正規化座標から元画像への変換を検証する。"""

import pytest

from vlm_env.benchmark_moondream_gmot import convert_boxes


cases = {
    "非正方形の画像で縦横を別々に復元": ({"x_min": 0.25, "y_min": 0.5, "x_max": 0.75, "y_max": 1.0}, (480, 540, 1440, 1080)),
    "境界をまたぐ枠を画像内に丸める": ({"x_min": -0.1, "y_min": 0.5, "x_max": 1.1, "y_max": 1.2}, (0, 540, 1920, 1080)),
    "境界の外にある枠を除く": ({"x_min": 1.1, "y_min": 0.5, "x_max": 1.3, "y_max": 0.6}, None),
    "非有限の枠を除く": ({"x_min": float("nan"), "y_min": 0.5, "x_max": 0.75, "y_max": 0.6}, None),
}


@pytest.mark.parametrize("case", cases, ids=list(cases))
def test_convert_boxes(case: str) -> None:
    """変換後の座標・ラベルと無効枠の除外を確認する。

    Args:
        case: 日本語ケースID
    Returns: なし
    """
    raw, expected = cases[case]
    detections = convert_boxes([raw], 1920, 1080, "ball")
    if expected is None:
        assert detections == [], case
    else:
        assert len(detections) == 1, case
        assert detections[0].label == "ball", case
        assert detections[0].bbox_xyxy == expected, case
