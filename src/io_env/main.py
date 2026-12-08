"""IO_ENVの動画入力と表示を行うエントリーポイント。"""

from __future__ import annotations

import logging
import math
import os
import time

import cv2

from io_env.frame_store import LatestFrameStore


LOGGER = logging.getLogger(__name__)
WINDOW_NAME = "IO_ENV"
QUIT_KEY = ord("q")
FALLBACK_FRAME_DELAY_MS = 33


def get_frame_delay_ms(fps: float) -> int:
    """FPSからOpenCVの表示待機時間を計算する。

    Args:
        fps: 動画から取得した1秒あたりのフレーム数。

    Returns:
        1フレームを表示する待機時間（ミリ秒）。
    """
    if not math.isfinite(fps) or fps <= 0:
        LOGGER.warning(
            "動画のFPSが無効なため、30 FPS相当で表示します: %s", fps
        )
        return FALLBACK_FRAME_DELAY_MS

    return max(1, round(1000 / fps))


def get_remaining_frame_delay_ms(frame_delay_ms: int, elapsed_ms: float) -> int:
    """フレーム処理後にFPS維持のため残す待機時間を計算する。

    Args:
        frame_delay_ms: 目標フレーム間隔（ミリ秒）。
        elapsed_ms: 読み込みと表示にかかった時間（ミリ秒）。

    Returns:
        OpenCVに渡す待機時間（ミリ秒）。処理が遅い場合も1ミリ秒以上とする。
    """
    return max(1, math.ceil(frame_delay_ms - elapsed_ms))


def display_frames(
    capture: cv2.VideoCapture,
    frame_delay_ms: int,
    frame_store: LatestFrameStore,
) -> None:
    """Captureからフレームを読み、ウィンドウに表示する。

    Args:
        capture: 開かれたOpenCVの動画Capture。
        frame_delay_ms: フレーム間の待機時間（ミリ秒）。
        frame_store: 最新フレームを保持するストア。

    Returns:
        なし。
    """
    while True:
        frame_started_at = time.perf_counter()
        has_frame, frame = capture.read()
        if not has_frame:
            return

        frame_store.update(frame)
        cv2.imshow(WINDOW_NAME, frame)
        elapsed_ms = (time.perf_counter() - frame_started_at) * 1000
        remaining_delay_ms = get_remaining_frame_delay_ms(frame_delay_ms, elapsed_ms)
        pressed_key = cv2.waitKey(remaining_delay_ms) & 0xFF
        if pressed_key == QUIT_KEY:
            return


def run_video(video_path: str, frame_store: LatestFrameStore) -> None:
    """動画ファイルを開き、FPSに合わせて表示する。

    Args:
        video_path: コンテナ内から参照する動画ファイルのパス。
        frame_store: 取得フレームを保持し、他の処理と共有するストア。

    Returns:
        なし。

    Raises:
        OSError: 動画ファイルを開けない場合。
    """
    capture = cv2.VideoCapture(video_path)
    try:
        if not capture.isOpened():
            raise OSError(f"動画を開けません: {video_path}")

        fps = capture.get(cv2.CAP_PROP_FPS)
        frame_delay_ms = get_frame_delay_ms(fps)
        display_frames(capture, frame_delay_ms, frame_store)
    finally:
        capture.release()
        cv2.destroyAllWindows()


def main(frame_store: LatestFrameStore | None = None) -> int:
    """環境変数の動画パスを使ってIO_ENVを実行する。

    Args:
        frame_store: 呼び出し元と共有する最新フレームストア。省略時は内部で作成する。

    Returns:
        正常終了時は0、動画パス未指定時は2、動画を開けない場合は1。
    """
    video_path = os.environ.get("VIDEO_PATH", "").strip()
    if not video_path:
        LOGGER.error("VIDEO_PATHを指定してください")
        return 2

    if frame_store is None:
        frame_store = LatestFrameStore()

    try:
        run_video(video_path, frame_store)
    except OSError as error:
        LOGGER.error("%s", error)
        return 1

    return 0


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    raise SystemExit(main())
