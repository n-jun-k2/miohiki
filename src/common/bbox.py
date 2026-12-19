"""BBOX の入力、生成と検証。"""

from enum import IntEnum

import numpy as np

class BoundingBoxSetting(IntEnum):
    """中央BBOXの割合と最小寸法。"""

    CENTER_WIDTH_PERCENT = 25
    CENTER_HEIGHT_PERCENT = 25
    PERCENTAGE_BASE = 100
    MINIMUM_SIZE_PX = 1


# 左上座標と幅・高さの順。フレーム間の受け渡しで変更されないようにする。
BoundingBox = tuple[int, int, int, int]


def validate_bbox_for_frame(
    bbox: BoundingBox,
    frame_width_px: int,
    frame_height_px: int,
) -> None:
    """BBOXが指定フレーム内に収まることを検証する。

    Args:
        bbox: 検証するピクセルBBOX。
        frame_width_px: 入力フレームの幅。
        frame_height_px: 入力フレームの高さ。

    Returns:
        なし。

    Raises:
        ValueError: BBOXまたはフレーム寸法が不正、またはBBOXがフレーム外の場合。
    """
    if (
        type(frame_width_px) is not int
        or type(frame_height_px) is not int
        or frame_width_px <= 0
        or frame_height_px <= 0
    ):
        raise ValueError("フレーム幅と高さは正の整数である必要があります")
    if len(bbox) != 4 or any(type(value) is not int for value in bbox):
        raise ValueError("BBOX座標と寸法は整数である必要があります")
    position = np.array(bbox[:2], dtype=object)
    size = np.array(bbox[2:], dtype=object)
    if np.any(position < 0) or np.any(size <= 0):
        raise ValueError("BBOX座標と寸法が不正です")
    outside = position + size > np.array((frame_width_px, frame_height_px), dtype=object)
    if outside[0]:
        raise ValueError("BBOXがフレーム右端からはみ出します")
    if outside[1]:
        raise ValueError("BBOXがフレーム下端からはみ出します")


def parse_bbox_input(
    x_text: str,
    y_text: str,
    width_text: str,
    height_text: str,
) -> BoundingBox | None:
    """環境変数のBBOX入力を解析する。未指定時はNoneを返す。

    Args:
        x_text: 左上X座標の文字列。
        y_text: 左上Y座標の文字列。
        width_text: 幅の文字列。
        height_text: 高さの文字列。

    Returns:
        入力されたピクセルBBOX。全項目未指定ならNone。

    Raises:
        ValueError: 一部欠落、非整数、負の座標、または正でない寸法の場合。
    """
    values = tuple(value.strip() for value in (x_text, y_text, width_text, height_text))
    if all(not value for value in values):
        return None
    if any(not value for value in values):
        raise ValueError("BBOX_X/Y/WIDTH/HEIGHTはすべて指定してください")

    try:
        x_px, y_px, width_px, height_px = (int(value) for value in values)
    except ValueError as error:
        raise ValueError("BBOX_X/Y/WIDTH/HEIGHTは整数ピクセルで指定してください") from error

    if x_px < 0 or y_px < 0:
        raise ValueError("BBOX_XとBBOX_Yは0以上で指定してください")
    if width_px <= 0 or height_px <= 0:
        raise ValueError("BBOX_WIDTHとBBOX_HEIGHTは1以上で指定してください")
    return (x_px, y_px, width_px, height_px)


def create_center_bbox(frame_width_px: int, frame_height_px: int) -> BoundingBox:
    """入力フレームの中央に幅・高さ各25%のBBOXを作る。

    Args:
        frame_width_px: 入力フレームの幅。
        frame_height_px: 入力フレームの高さ。

    Returns:
        フレーム中央に配置した整数ピクセルBBOX。

    Raises:
        ValueError: フレーム寸法が正でない、または整数でない場合。
    """
    if (
        type(frame_width_px) is not int
        or type(frame_height_px) is not int
        or frame_width_px <= 0
        or frame_height_px <= 0
    ):
        raise ValueError("フレーム幅と高さは正の整数である必要があります")

    frame_size = np.array((frame_width_px, frame_height_px), dtype=object)
    percentages = np.array(
        (BoundingBoxSetting.CENTER_WIDTH_PERCENT, BoundingBoxSetting.CENTER_HEIGHT_PERCENT),
        dtype=object,
    )
    size = np.maximum(
        frame_size * percentages // BoundingBoxSetting.PERCENTAGE_BASE,
        BoundingBoxSetting.MINIMUM_SIZE_PX,
    )
    position = (frame_size - size) // 2
    return (int(position[0]), int(position[1]), int(size[0]), int(size[1]))
