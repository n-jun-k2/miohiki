"""フレーム座標の共通型と検証。"""

import numpy as np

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
