"""IO_ENVが使う固定BBOXの入力・生成・検証。"""

from __future__ import annotations

import numpy as np

from io_env.enums.bbox import BoundingBoxSetting

from common.bbox import BoundingBox, validate_bbox_for_frame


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
