"""IO_ENVの映像入力と表示を行うエントリーポイント。"""

from __future__ import annotations

import logging
import math
import os
import time
from contextlib import ExitStack

import cv2

from common.logging_config import configure_logging
from io_env.annotated_publisher import AnnotatedFramePublisher, UnknownSourceTime
from common.bbox import (
    BoundingBox,
    create_center_bbox,
    parse_bbox_input,
    validate_bbox_for_frame,
)
from common.cv_helper import open_video_capture, read_frames
from common.zenoh_enums import AnnotatedFrameKey, InitialBboxKey
from io_env.enums.capture import (
    CameraSetting,
    DisplayKey,
    EnvironmentVariable,
    ExitCode,
    FrameTiming,
    InputSource,
    WindowName,
)
from common.zenoh_publisher import (
    FrameIdentity,
    FramePublisherSettings,
    OverlayProfile,
    ZenohFramePublisher,
)
from io_env.tracking_display import TrackingDisplay
from io_env.tracking_results import TrackingResultReader


LOGGER = logging.getLogger(__name__)


def parse_video_playback_fps(value: str) -> float | None:
    """動画の再生 FPS 設定を解析する。

    Args:
        value: 任意の再生 FPS の文字列。
    Returns:
        指定された FPS。空文字の場合は None。
    Raises:
        ValueError: 数値でない、有効範囲外、または有限でない場合。
    """
    text = value.strip()
    if not text:
        return None
    try:
        fps = float(text)
    except ValueError as error:
        raise ValueError("VIDEO_PLAYBACK_FPSは正の有限数で指定してください") from error
    if not math.isfinite(fps) or fps < FrameTiming.MILLISECONDS_PER_SECOND / FrameTiming.MAXIMUM_DELAY_MS:
        raise ValueError("VIDEO_PLAYBACK_FPSは表示可能な正の有限数で指定してください")
    return fps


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
    frame_publisher: AnnotatedFramePublisher | None = None,
    bbox_input: BoundingBox | None = None,
    tracking_display: TrackingDisplay | None = None,
) -> None:
    """Captureからフレームを読み、ウィンドウに表示する。

    Args:
        capture: 開かれたOpenCVの動画Capture。
        frame_delay_ms: フレーム間の待機時間（ミリ秒）。
        frame_publisher: 指定時は取得画像をZenohへ送るPublisher。
        bbox_input: 指定した固定BBOX。省略時は最初のフレーム中央を使う。
        tracking_display: 最新の追跡結果を表示する描画器。

    Returns:
        なし。
    """
    fixed_bbox = bbox_input
    for frame, frame_started_at in read_frames(capture):
        frame_height_px, frame_width_px = frame.shape[:2]
        if fixed_bbox is None:
            fixed_bbox = create_center_bbox(frame_width_px, frame_height_px)
        validate_bbox_for_frame(fixed_bbox, frame_width_px, frame_height_px)

        if frame_publisher is not None:
            frame_publisher.submit(
                frame,
                source_time=UnknownSourceTime(kind="unknown"),
                initial_bbox=fixed_bbox,
            )
        display_frame = tracking_display.update(frame) if tracking_display is not None else frame
        cv2.imshow(WindowName.IO_ENV, display_frame)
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
    frame_publisher: AnnotatedFramePublisher | None = None,
    bbox_input: BoundingBox | None = None,
    tracking_display: TrackingDisplay | None = None,
    playback_fps: float | None = None,
) -> None:
    """動画またはカメラのCaptureを開き、FPSに合わせて表示する。

    Args:
        input_source: 動画ファイルのパス、またはOpenCVのカメラID。
        frame_publisher: 指定時は取得画像をZenohへ送るPublisher。
        bbox_input: 指定した固定BBOX。省略時は最初のフレーム中央を使う。
        tracking_display: 指定時は追跡結果を表示する。
        playback_fps: 動画の再生 FPS。未指定時とカメラでは入力の FPS を使用する。

    Returns:
        なし。

    Raises:
        OSError: Captureを開けない場合。
    """
    try:
        with open_video_capture(input_source, cv2.VideoCapture) as capture:
            if isinstance(input_source, str) and playback_fps is not None:
                fps = playback_fps
            else:
                fps = capture.get(cv2.CAP_PROP_FPS)
            frame_delay_ms = get_frame_delay_ms(fps)
            display_frames(
                capture,
                frame_delay_ms,
                frame_publisher,
                bbox_input,
                tracking_display,
            )
    finally:
        cv2.destroyAllWindows()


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


def start_frame_publisher(
    stack: ExitStack,
    input_source: str | int,
    listen_endpoint: str,
    connect_endpoint: str,
) -> tuple[AnnotatedFramePublisher | None, TrackingDisplay | None]:
    """設定されていれば Publisher を開始し、終了処理を登録する。

    Args:
        stack: Publisher の終了処理を保持するスタック。
        input_source: 動画パスまたはカメラ ID。
        listen_endpoint: Zenoh の待受先。
        connect_endpoint: Zenoh の接続先。

    Returns:
        開始した Publisher と追跡表示器。未設定または開始失敗時は (None, None)。
    """
    if not listen_endpoint and not connect_endpoint:
        return None, None

    camera_id = str(input_source) if isinstance(input_source, int) else FrameIdentity.VIDEO
    settings = FramePublisherSettings(
        io_env_id=FrameIdentity.IO_ENV,
        camera_id=camera_id,
        connect_endpoint=connect_endpoint,
        listen_endpoint=listen_endpoint,
        overlay_profile=OverlayProfile.RAW_FRAME,
        initial_bbox_key=os.environ.get("INITIAL_BBOX_KEY", InitialBboxKey.PREFIX),
        frame_key=os.environ.get("FRAME_KEY", AnnotatedFrameKey.PREFIX),
    )
    try:
        zenoh_publisher = stack.enter_context(ZenohFramePublisher(settings))
        reader = TrackingResultReader(zenoh_publisher.key, zenoh_publisher.query_results)
        reader.start()
        stack.callback(reader.close)
        display = TrackingDisplay(zenoh_publisher.key, reader)
        publisher = stack.enter_context(AnnotatedFramePublisher(publisher=zenoh_publisher))
        return publisher, display
    except Exception:
        LOGGER.exception("Zenoh Publisherを開始できないため、画像取得だけ続けます")
        return None, None


def main() -> int:
    """環境変数で選んだ動画またはカメラ入力でIO_ENVを実行する。

    Args:
        なし。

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
        bbox_input = parse_bbox_input(
            os.environ.get(EnvironmentVariable.BBOX_X, ""),
            os.environ.get(EnvironmentVariable.BBOX_Y, ""),
            os.environ.get(EnvironmentVariable.BBOX_WIDTH, ""),
            os.environ.get(EnvironmentVariable.BBOX_HEIGHT, ""),
        )
        playback_fps = parse_video_playback_fps(
            os.environ.get(EnvironmentVariable.VIDEO_PLAYBACK_FPS, "")
        )
    except ValueError as error:
        LOGGER.error("%s", error)
        return ExitCode.INVALID_CONFIGURATION

    try:
        with ExitStack() as stack:
            frame_publisher, tracking_display = start_frame_publisher(
                stack,
                input_source,
                os.environ.get(EnvironmentVariable.ZENOH_LISTEN, ""),
                os.environ.get(EnvironmentVariable.ZENOH_CONNECT, ""),
            )
            run_capture(input_source, frame_publisher, bbox_input, tracking_display, playback_fps)
    except ValueError as error:
        LOGGER.error("%s", error)
        return ExitCode.INVALID_CONFIGURATION
    except OSError as error:
        LOGGER.error("%s", error)
        return ExitCode.CAPTURE_ERROR

    return ExitCode.SUCCESS


if __name__ == "__main__":
    configure_logging()
    raise SystemExit(main())
