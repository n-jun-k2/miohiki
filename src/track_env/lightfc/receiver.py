"""IO_ENV の Zenoh Sample からフレームと初期 BBOX を読み取る。"""

from __future__ import annotations

from typing import Protocol

import cv2
import numpy as np

from common.zenoh_frames import ReceivedFrame
from common.bbox import BoundingBox, validate_bbox_for_frame


class Tracker(Protocol):
    """受信フレームの初期化と追跡に必要な操作。"""

    def initialize(self, image: np.ndarray, info: dict) -> object:
        """初期フレームと座標を渡す。

        Args:
            image: RGB 画像。
            info: 初期 BBOX を含む情報。
        Returns:
            追跡器の初期化結果。
        """
        ...

    def track(self, image: np.ndarray) -> dict:
        """フレームを追跡する。

        Args:
            image: RGB 画像。
        Returns:
            target_bbox を含む追跡結果。
        """
        ...


class FrameTracker:
    """一つの配信ストリームを順序を保って追跡する。"""

    def __init__(self, tracker: Tracker) -> None:
        """追跡器を保持する。

        Args:
            tracker: 初期化前の追跡器。
        Returns:
            なし。
        """
        self.tracker = tracker
        self.stream_key: str | None = None
        self.last_seq: int | None = None

    def reset(self) -> None:
        """追跡を未初期化状態へ戻す。

        Args:
            なし。
        Returns:
            なし。
        """
        self.stream_key = None
        self.last_seq = None

    def process(self, frame: ReceivedFrame, initial_bbox: BoundingBox | None = None) -> dict | None:
        """最初の受信フレームで初期化し、後続フレームを追跡する。

        Args:
            frame: 復号したフレーム。
            initial_bbox: 専用入力先から取得した初期 BBOX。
        Returns:
            対応するキー・番号・BBOX、または別ストリームや重複時は None。
        """
        if self.stream_key is not None and frame.stream_key != self.stream_key:
            return None
        if self.last_seq is not None and frame.frame_seq <= self.last_seq:
            return None
        if self.stream_key is None:
            if initial_bbox is None:
                return None
            height, width = frame.image.shape[:2]
            validate_bbox_for_frame(initial_bbox, width, height)
        image = cv2.cvtColor(frame.image, cv2.COLOR_BGR2RGB)
        if self.stream_key is None:
            self.tracker.initialize(image, {"init_bbox": list(initial_bbox)})
            bbox = list(initial_bbox)
            event = "initialized"
        else:
            bbox = self.tracker.track(image)["target_bbox"]
            event = "tracked"
        self.stream_key = frame.stream_key
        self.last_seq = frame.frame_seq
        return {"key": frame.stream_key, "frame_seq": frame.frame_seq, "event": event, "bbox": bbox}
