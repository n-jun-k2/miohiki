"""最新のフレームに最新の追跡 BBOX を描画する。"""

import logging
from enum import IntEnum
from typing import Protocol

import cv2
import numpy as np

from common.zenoh_results import TrackingResult, decode_result


LOGGER = logging.getLogger(__name__)


class DisplaySetting(IntEnum):
    """BBOX の描画設定。"""

    GREEN = 255
    ZERO = 0
    LINE_WIDTH_PX = 3


class ResultSubscriber(Protocol):
    """最新結果を待たずに読み取る Zenoh 購読者。"""

    def try_recv(self) -> object | None:
        """次の Sample がなければ None を返す。

        Args:
            なし。
        Returns:
            Zenoh Sample または None。
        """
        ...


class TrackingDisplay:
    """最新の追跡結果を保持して入力画像へ描画する。"""

    def __init__(self, frame_key: str, subscriber: ResultSubscriber) -> None:
        """対象ストリームと結果の購読者を保持する。

        Args:
            frame_key: この IO_ENV の入力フレームキー。
            subscriber: 最新結果を保持する Zenoh 購読者。
        Returns:
            なし。
        """
        self.frame_key = frame_key
        self.subscriber = subscriber
        self.latest: TrackingResult | None = None

    def update(self, frame: np.ndarray) -> np.ndarray:
        """到着済みの最新結果を読み、現在の入力画像へ描画する。

        Args:
            frame: 現在取得した BGR 画像。
        Returns:
            BBOX を描画した画像。結果がない場合は入力画像。
        """
        sample = self.subscriber.try_recv()
        if sample is not None:
            try:
                result = decode_result(str(sample.key_expr), sample.payload.to_bytes(), self.frame_key, self.frame_key.rsplit('/', 3)[0])
            except ValueError as error:
                LOGGER.warning("不正な追跡結果を破棄: %s", error)
            else:
                if self.latest is None or result.frame_seq > self.latest.frame_seq:
                    self.latest = result
        if self.latest is None:
            return frame
        x, y, width, height = self.latest.bbox
        image_height, image_width = frame.shape[:2]
        if x + width > image_width or y + height > image_height:
            LOGGER.warning("画像外の追跡 BBOX を描画しません: seq=%s", self.latest.frame_seq)
            return frame
        annotated = frame.copy()
        cv2.rectangle(
            annotated, (round(x), round(y)), (round(x + width), round(y + height)),
            (DisplaySetting.ZERO, DisplaySetting.GREEN, DisplaySetting.ZERO),
            DisplaySetting.LINE_WIDTH_PX,
        )
        return annotated
