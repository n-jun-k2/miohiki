"""IO_ENVの映像入力と表示を行うエントリーポイント。"""

from __future__ import annotations

import logging
import math
import os
import time
from contextlib import ExitStack
from enum import IntEnum, StrEnum

import cv2

from io_env.annotated_publisher import AnnotatedFramePublisher, UnknownSourceTime
from io_env.frame_store import LatestFrameStore
from io_env.zenoh_publisher import (
    FrameIdentity,
    FramePublisherSettings,
    OverlayProfile,
    ZenohFramePublisher,
)


LOGGER = logging.getLogger(__name__)


class WindowName(StrEnum):
    """IO_ENVで使用する表示ウィンドウ名。"""

    IO_ENV = "IO_ENV"


class FrameTiming(IntEnum):
    """フレーム表示タイミングの固定値。"""

    INVALID_FPS_THRESHOLD = 0
    MINIMUM_DELAY_MS = 1
    MILLISECONDS_PER_SECOND = 1000
    FALLBACK_FPS = 30
    FALLBACK_DELAY_MS = 33


class CameraSetting(IntEnum):
    """カメラ入力設定の境界値。"""

    MINIMUM_ID = 0


class DisplayKey(IntEnum):
    """表示画面で受け付ける終了キー。"""

    QUIT = ord("q")
    CODE_MASK = 0xFF


class ExitCode(IntEnum):
    """IO_ENVのプロセス終了コード。"""

    SUCCESS = 0
    CAPTURE_ERROR = 1
    INVALID_CONFIGURATION = 2


class InputSource(StrEnum):
    """IO_ENVが選択できる映像入力方式。"""

    VIDEO = "video"
    CAMERA = "camera"


class EnvironmentVariable(StrEnum):
    """IO_ENVが読み取る環境変数名。"""

    INPUT_SOURCE = "INPUT_SOURCE"
    VIDEO_PATH = "VIDEO_PATH"
    CAMERA_ID = "CAMERA_ID"
    ZENOH_LISTEN = "ZENOH_LISTEN"
    ZENOH_CONNECT = "ZENOH_CONNECT"


def get_frame_delay_ms(fps: float) -> int:
    """入力映像のFPSからOpenCVの表示待機時間を計算する。

    Args:
        fps: 動画から取得した1秒あたりのフレーム数。

    Returns:
        1フレームを表示する待機時間（ミリ秒）。
    """
    if not math.isfinite(fps) or fps <= FrameTiming.INVALID_FPS_THRESHOLD:
        LOGGER.warning(
            "入力映像のFPSが無効なため、%s FPS相当で表示します: %s",
            FrameTiming.FALLBACK_FPS,
            fps,
        )
        return FrameTiming.FALLBACK_DELAY_MS

    return max(
        FrameTiming.MINIMUM_DELAY_MS,
        round(FrameTiming.MILLISECONDS_PER_SECOND / fps),
    )


def get_remaining_frame_delay_ms(frame_delay_ms: int, elapsed_ms: float) -> int:
    """フレーム処理後にFPS維持のため残す待機時間を計算する。

    Args:
        frame_delay_ms: 目標フレーム間隔（ミリ秒）。
        elapsed_ms: 読み込みと表示にかかった時間（ミリ秒）。

    Returns:
        OpenCVに渡す待機時間（ミリ秒）。処理が遅い場合も1ミリ秒以上とする。
    """
    return max(
        FrameTiming.MINIMUM_DELAY_MS,
        math.ceil(frame_delay_ms - elapsed_ms),
    )


def display_frames(
    capture: cv2.VideoCapture,
    frame_delay_ms: int,
    frame_store: LatestFrameStore,
    frame_publisher: AnnotatedFramePublisher | None = None,
) -> None:
    """Captureからフレームを読み、ウィンドウに表示する。

    Args:
        capture: 開かれたOpenCVの動画Capture。
        frame_delay_ms: フレーム間の待機時間（ミリ秒）。
        frame_store: 最新フレームを保持するストア。
        frame_publisher: 指定時は取得画像をZenohへ送るPublisher。

    Returns:
        なし。
    """
    while True:
        frame_started_at = time.perf_counter()
        has_frame, frame = capture.read()
        if not has_frame:
            return

        frame_store.update(frame)
        if frame_publisher is not None:
            frame_publisher.submit(
                frame,
                source_time=UnknownSourceTime(kind="unknown"),
            )
        cv2.imshow(WindowName.IO_ENV, frame)
        elapsed_ms = (
            (time.perf_counter() - frame_started_at)
            * FrameTiming.MILLISECONDS_PER_SECOND
        )
        remaining_delay_ms = get_remaining_frame_delay_ms(frame_delay_ms, elapsed_ms)
        pressed_key = cv2.waitKey(remaining_delay_ms) & DisplayKey.CODE_MASK
        if pressed_key == DisplayKey.QUIT:
            return


def run_capture(
    input_source: str | int,
    frame_store: LatestFrameStore,
    frame_publisher: AnnotatedFramePublisher | None = None,
) -> None:
    """動画またはカメラのCaptureを開き、FPSに合わせて表示する。

    Args:
        input_source: 動画ファイルのパス、またはOpenCVのカメラID。
        frame_store: 取得フレームを保持し、他の処理と共有するストア。
        frame_publisher: 指定時は取得画像をZenohへ送るPublisher。

    Returns:
        なし。

    Raises:
        OSError: Captureを開けない場合。
    """
    capture = cv2.VideoCapture(input_source)
    try:
        if not capture.isOpened():
            raise OSError(get_capture_error_message(input_source))

        fps = capture.get(cv2.CAP_PROP_FPS)
        frame_delay_ms = get_frame_delay_ms(fps)
        display_frames(capture, frame_delay_ms, frame_store, frame_publisher)
    finally:
        capture.release()
        cv2.destroyAllWindows()


def get_capture_error_message(input_source: str | int) -> str:
    """入力元に応じてCaptureを開けない場合のメッセージを返す。

    Args:
        input_source: 動画ファイルのパス、またはOpenCVのカメラID。

    Returns:
        入力元を特定できる日本語のエラーメッセージ。
    """
    if isinstance(input_source, int):
        return f"カメラを開けません (ID: {input_source})"
    return f"動画を開けません: {input_source}"


def run_video(
    video_path: str,
    frame_store: LatestFrameStore,
    frame_publisher: AnnotatedFramePublisher | None = None,
) -> None:
    """動画ファイルを開き、FPSに合わせて表示する。

    Args:
        video_path: コンテナ内から参照する動画ファイルのパス。
        frame_store: 取得フレームを保持し、他の処理と共有するストア。
        frame_publisher: 指定時は取得画像をZenohへ送るPublisher。

    Returns:
        なし。

    Raises:
        OSError: 動画ファイルを開けない場合。
    """
    run_capture(video_path, frame_store, frame_publisher)


def run_camera(
    camera_id: int,
    frame_store: LatestFrameStore,
    frame_publisher: AnnotatedFramePublisher | None = None,
) -> None:
    """指定したOpenCVカメラIDを開き、映像を表示する。

    Args:
        camera_id: OpenCVが選択するカメラID。
        frame_store: 取得フレームを保持し、他の処理と共有するストア。
        frame_publisher: 指定時は取得画像をZenohへ送るPublisher。

    Returns:
        なし。

    Raises:
        OSError: 指定したカメラを開けない場合。
    """
    run_capture(camera_id, frame_store, frame_publisher)


def resolve_input_source(input_mode: str, video_path: str, camera_id_text: str) -> str | int:
    """入力設定からOpenCVへ渡す動画パスまたはカメラIDを解決する。

    Args:
        input_mode: `video`または`camera`。
        video_path: 動画入力時に使うファイルパス。
        camera_id_text: カメラ入力時に使うIDの文字列。

    Returns:
        OpenCVに渡す動画パスまたは0以上のカメラID。

    Raises:
        ValueError: 入力方式または対応する設定値が不正な場合。
    """
    normalized_mode = input_mode.strip().lower()
    try:
        source_mode = InputSource(normalized_mode)
    except ValueError as error:
        raise ValueError(
            f"{EnvironmentVariable.INPUT_SOURCE}は{InputSource.VIDEO}または"
            f"{InputSource.CAMERA}を指定してください: "
            f"{normalized_mode}"
        ) from error

    if source_mode is InputSource.VIDEO:
        normalized_video_path = video_path.strip()
        if not normalized_video_path:
            raise ValueError(f"{EnvironmentVariable.VIDEO_PATH}を指定してください")
        return normalized_video_path

    normalized_camera_id = camera_id_text.strip()
    error_message = (
        f"{EnvironmentVariable.CAMERA_ID}は{CameraSetting.MINIMUM_ID}以上の整数を指定してください: "
        f"{normalized_camera_id}"
    )
    try:
        camera_id = int(normalized_camera_id)
    except ValueError as error:
        raise ValueError(error_message) from error
    if camera_id < CameraSetting.MINIMUM_ID:
        raise ValueError(error_message)
    return camera_id


def main(frame_store: LatestFrameStore | None = None) -> int:
    """環境変数で選んだ動画またはカメラ入力でIO_ENVを実行する。

    Args:
        frame_store: 呼び出し元と共有する最新フレームストア。省略時は内部で作成する。

    Returns:
        正常終了時は0、入力設定が不正な場合は2、入力を開けない場合は1。
    """
    try:
        input_source = resolve_input_source(
            os.environ.get(EnvironmentVariable.INPUT_SOURCE, InputSource.VIDEO),
            os.environ.get(EnvironmentVariable.VIDEO_PATH, ""),
            os.environ.get(
                EnvironmentVariable.CAMERA_ID,
                str(CameraSetting.MINIMUM_ID),
            ),
        )
    except ValueError as error:
        LOGGER.error("%s", error)
        return ExitCode.INVALID_CONFIGURATION

    if frame_store is None:
        frame_store = LatestFrameStore()

    try:
        with ExitStack() as stack:
            frame_publisher = None
            listen_endpoint = os.environ.get(EnvironmentVariable.ZENOH_LISTEN, "")
            connect_endpoint = os.environ.get(EnvironmentVariable.ZENOH_CONNECT, "")
            if listen_endpoint or connect_endpoint:
                try:
                    zenoh_publisher = stack.enter_context(
                        ZenohFramePublisher(
                            FramePublisherSettings(
                                io_env_id=FrameIdentity.IO_ENV,
                                camera_id=(
                                    str(input_source)
                                    if isinstance(input_source, int)
                                    else FrameIdentity.VIDEO
                                ),
                                connect_endpoint=connect_endpoint,
                                listen_endpoint=listen_endpoint,
                                overlay_profile=OverlayProfile.RAW_FRAME,
                            )
                        )
                    )
                    frame_publisher = stack.enter_context(
                        AnnotatedFramePublisher(publisher=zenoh_publisher)
                    )
                except Exception:
                    LOGGER.exception("Zenoh Publisherを開始できないため、画像取得だけ続けます")
            run_capture(input_source, frame_store, frame_publisher)
    except OSError as error:
        LOGGER.error("%s", error)
        return ExitCode.CAPTURE_ERROR

    return ExitCode.SUCCESS


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    raise SystemExit(main())
