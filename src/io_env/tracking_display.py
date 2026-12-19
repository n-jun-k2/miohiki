"""最新のフレームに最新の追跡 BBOX を描画する。"""

import logging
from enum import IntEnum
from typing import Protocol

import cv2
import numpy as np

from common.zenoh_results import TrackingResult


LOGGER = logging.getLogger(__name__)


class DisplaySetting(IntEnum):
    """BBOX の描画設定。"""

    GREEN = 255
    ZERO = 0
    LINE_WIDTH_PX = 3


class ResultReader(Protocol):
    """問い合わせで得た結果を待たずに読み取る。"""

    def latest(self) -> TrackingResult | None:
        """現在の結果を返す。

        Args:
            なし。
        Returns:
            追跡結果または None。
        """
        ...


class TrackingDisplay:
    """最新の追跡結果を保持して入力画像へ描画する。"""

    def __init__(self, frame_key: str, reader: ResultReader) -> None:
        """対象ストリームと結果の購読者を保持する。

        Args:
            frame_key: この IO_ENV の入力フレームキー。
            reader: 最新の問い合わせ結果を保持する読み取り器。
        Returns:
            なし。
        """
        self.frame_key = frame_key
        self.reader = reader

    def update(self, frame: np.ndarray) -> np.ndarray:
        """到着済みの最新結果を読み、現在の入力画像へ描画する。

        Args:
            frame: 現在取得した BGR 画像。
        Returns:
            BBOX を描画した画像。結果がない場合は入力画像。
        """
        result = self.reader.latest()
        if result is None or result.frame_key != self.frame_key:
            return frame
        x, y, width, height = result.bbox
        image_height, image_width = frame.shape[:2]
        if x + width > image_width or y + height > image_height:
            LOGGER.warning("画像外の追跡 BBOX を描画しません: seq=%s", result.frame_seq)
            return frame
        annotated = frame.copy()
        cv2.rectangle(
            annotated, (round(x), round(y)), (round(x + width), round(y + height)),
            (DisplaySetting.ZERO, DisplaySetting.GREEN, DisplaySetting.ZERO),
            DisplaySetting.LINE_WIDTH_PX,
        )
        return annotated
