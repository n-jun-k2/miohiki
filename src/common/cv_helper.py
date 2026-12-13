"""OpenCV の映像入力とフレーム反復。"""

from collections.abc import Callable, Iterator
from contextlib import contextmanager
import time

import cv2
import numpy as np


@contextmanager
def open_video_capture(
    input_source: str | int,
    capture_factory: Callable[[str | int], cv2.VideoCapture],
) -> Iterator[cv2.VideoCapture]:
    """映像入力を開き、使用後は必ず解放する。

    Args:
        input_source: 動画パスまたはカメラ ID。
        capture_factory: OpenCV Capture の生成関数。

    Returns:
        開いた Capture を渡すコンテキストマネージャー。

    Raises:
        OSError: 入力を開けない場合。
    """
    capture = capture_factory(input_source)
    try:
        if not capture.isOpened():
            if isinstance(input_source, int):
                raise OSError(f"カメラを開けません (ID: {input_source})")
            raise OSError(f"動画を開けません: {input_source}")
        yield capture
    finally:
        capture.release()


def read_frames(capture: cv2.VideoCapture) -> Iterator[tuple[np.ndarray, float]]:
    """Capture から終端までフレームを順に返す。

    Args:
        capture: 開いた動画またはカメラの Capture。

    Returns:
        フレームと、その読み取り開始時の単調時計を返す反復子。
    """
    while True:
        started_at = time.perf_counter()
        has_frame, frame = capture.read()
        if not has_frame:
            return
        yield frame, started_at
