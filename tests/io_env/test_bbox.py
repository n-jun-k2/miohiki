"""固定 BBOX の入力とフレーム境界を検証する。"""

import pytest

from io_env.bbox import create_center_bbox, parse_bbox_input, validate_bbox_for_frame


center_cases = [
    ("通常サイズ", 640, 480, (240, 180, 160, 120)),
    ("端数の切り捨て", 7, 9, (3, 3, 1, 2)),
    ("最小サイズ", 1, 1, (0, 0, 1, 1)),
]


@pytest.mark.parametrize("case,width,height,expected", center_cases, ids=[c[0] for c in center_cases])
def test_center_bbox(case: str, width: int, height: int, expected: tuple[int, int, int, int]) -> None:
    """中央 BBOX と最小寸法を確認する。

    Args:
        case: ケース名。
        width: フレーム幅。
        height: フレーム高さ。
        expected: 期待する BBOX。

    Returns:
        なし。
    """
    assert create_center_bbox(width, height) == expected, case
    validate_bbox_for_frame(expected, width, height)


invalid_cases = [
    ("右端を超える", (9, 0, 2, 1)),
    ("下端を超える", (0, 9, 1, 2)),
    ("幅がゼロ", (0, 0, 0, 1)),
    ("負の座標", (-1, 0, 1, 1)),
    ("真偽値", (True, 0, 1, 1)),
    ("巨大な値", (10**100, 0, 1, 1)),
]


@pytest.mark.parametrize("case,bbox", invalid_cases, ids=[c[0] for c in invalid_cases])
def test_invalid_bbox(case: str, bbox: tuple[int, int, int, int]) -> None:
    """不正な BBOX を拒否する。

    Args:
        case: ケース名。
        bbox: 検証する BBOX。

    Returns:
        なし。
    """
    with pytest.raises(ValueError):
        validate_bbox_for_frame(bbox, 10, 10)


input_cases = [
    ("未指定", ("", "", "", ""), None),
    ("指定あり", (" 1 ", "2", "3", "4"), (1, 2, 3, 4)),
]


@pytest.mark.parametrize("case,values,expected", input_cases, ids=[c[0] for c in input_cases])
def test_parse_bbox(case: str, values: tuple[str, str, str, str], expected: tuple[int, int, int, int] | None) -> None:
    """環境変数を固定 BBOX に変換する。

    Args:
        case: ケース名。
        values: 入力文字列。
        expected: 期待する BBOX。

    Returns:
        なし。
    """
    assert parse_bbox_input(*values) == expected, case
