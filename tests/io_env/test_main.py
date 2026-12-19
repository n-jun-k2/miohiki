"""IO_ENVの動画入力・表示・終了動作を検証する。"""

from __future__ import annotations

import math
from unittest.mock import MagicMock, Mock, call

import pytest

from io_env import main as io_main


class FakeFrame(bytearray):
    """画像寸法を備えたテスト用フレーム。"""

    shape = (8, 8, 3)


class FakeCapture:
    """OpenCV Captureのテスト用代替。"""

    def __init__(self, opened: bool, fps: float, frames: list[bytes]) -> None:
        """FakeCaptureを初期化する。

        Args:
            opened: Captureが開けたかどうか。
            fps: 動画のFPS。
            frames: 順番に返すフレーム。

        Returns:
            なし。
        """
        self.opened = opened
        self.fps = fps
        self.frames = frames
        self.read_index = 0
        self.released = False

    def isOpened(self) -> bool:
        """Captureが開いているか返す。

        Args:
            なし。

        Returns:
            初期化時に指定されたOpen状態。
        """
        return self.opened

    def get(self, property_id: int) -> float:
        """FPSプロパティを返す。

        Args:
            property_id: OpenCVのプロパティ番号。

        Returns:
            動画のFPS。
        """
        return self.fps

    def read(self) -> tuple[bool, bytearray | None]:
        """次のフレームを返す。

        Args:
            なし。

        Returns:
            フレームがあれば成功状態とフレーム、なければ失敗状態とNone。
        """
        if self.read_index >= len(self.frames):
            return False, None

        frame = FakeFrame(self.frames[self.read_index])
        self.read_index += 1
        return True, frame

    def release(self) -> None:
        """Captureを解放したことを記録する。

        Args:
            なし。

        Returns:
            なし。
        """
        self.released = True


class FakeOpenCv:
    """OpenCV表示APIのテスト用代替。"""

    CAP_PROP_FPS = 5

    def __init__(self, capture: FakeCapture, keys: list[int]) -> None:
        """FakeOpenCvを初期化する。

        Args:
            capture: 動画Captureの代替。
            keys: waitKeyから順に返すキーコード。

        Returns:
            なし。
        """
        self.capture = capture
        self.keys = keys
        self.input_sources: list[str | int] = []
        self.displayed_frames: list[bytearray] = []
        self.wait_delays: list[int] = []
        self.windows_destroyed = False

    def VideoCapture(self, input_source: str | int) -> FakeCapture:
        """指定した動画パスまたはカメラIDを記録してFakeCaptureを返す。

        Args:
            input_source: 動画ファイルのパスまたはOpenCVのカメラID。

        Returns:
            テスト用動画Capture。
        """
        self.input_sources.append(input_source)
        return self.capture

    def imshow(self, window_name: str, frame: bytearray) -> None:
        """表示対象のフレームを記録する。

        Args:
            window_name: 表示ウィンドウ名。
            frame: 表示する動画フレーム。

        Returns:
            なし。
        """
        self.displayed_frames.append(frame)

    def waitKey(self, delay_ms: int) -> int:
        """待機時間を記録し、次のキーコードを返す。

        Args:
            delay_ms: OpenCVの待機時間。

        Returns:
            次のキーコード。入力がなければ-1。
        """
        self.wait_delays.append(delay_ms)
        if not self.keys:
            return -1

        return self.keys.pop(0)

    def destroyAllWindows(self) -> None:
        """ウィンドウを破棄したことを記録する。

        Args:
            なし。

        Returns:
            なし。
        """
        self.windows_destroyed = True


class FakeClock:
    """単調時計のテスト用代替。"""

    def __init__(self, timestamps: list[float]) -> None:
        """FakeClockを初期化する。

        Args:
            timestamps: 順番に返す時刻。

        Returns:
            なし。
        """
        self.timestamps = timestamps

    def __call__(self) -> float:
        """次の時刻を返す。

        Args:
            なし。

        Returns:
            次に設定された時刻。
        """
        return self.timestamps.pop(0)


cases = [
    ("正常系：動画末尾まで表示する", True, [b"frame-1", b"frame-2"], [], None, 2),
    ("正常系：qキーで終了する", True, [b"frame-1", b"frame-2"], [ord("q")], None, 1),
    ("異常系：動画を開けない", False, [], [], "動画を開けません: video.mp4", 0),
]


@pytest.mark.parametrize("case,opened,frames,keys,error,display_count", cases, ids=[case[0] for case in cases])
def test_run_capture_video(
    case: str,
    opened: bool,
    frames: list[bytes],
    keys: list[int],
    error: str | None,
    display_count: int,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """EOF、終了キー、動画を開けない場合の表示と解放を確認する。

    Args:
        case: テストケース名。
        opened: Captureが開けるかどうか。
        frames: テスト動画のフレーム。
        keys: waitKeyへ渡すキーコード。
        error: 期待するエラーメッセージ。正常系ではNone。
        display_count: 表示を期待するフレーム数。
        monkeypatch: OpenCV依存を置き換えるpytest fixture。

    Returns:
        なし。
    """
    capture = FakeCapture(opened=opened, fps=25.0, frames=frames)
    fake_cv2 = FakeOpenCv(capture=capture, keys=keys)
    monkeypatch.setattr(io_main, "cv2", fake_cv2)
    timestamps: list[float] = []
    for frame_index in range(display_count):
        timestamp = frame_index * 0.1
        timestamps.extend([timestamp, timestamp])
    timestamps.append(display_count * 0.1)
    monkeypatch.setattr(io_main.time, "perf_counter", FakeClock(timestamps))

    if error is None:
        io_main.run_capture("video.mp4")
    else:
        with pytest.raises(OSError, match=error):
            io_main.run_capture("video.mp4")

    assert fake_cv2.input_sources == ["video.mp4"], case
    assert len(fake_cv2.displayed_frames) == display_count, case
    assert fake_cv2.wait_delays == [40] * display_count, case
    assert capture.released, case
    assert fake_cv2.windows_destroyed, case
    assert fake_cv2.displayed_frames == frames[:display_count], case


camera_cases = [
    ("正常系：指定IDのカメラ映像を表示する", 2, True, None, 1),
    ("異常系：指定IDのカメラを開けない", 0, False, "カメラを開けません (ID: 0)", 0),
]


@pytest.mark.parametrize(
    "case,camera_id,opened,error,display_count",
    camera_cases,
    ids=[case[0] for case in camera_cases],
)
def test_run_capture_camera(
    case: str,
    camera_id: int,
    opened: bool,
    error: str | None,
    display_count: int,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """指定IDでカメラを開き、表示とCapture解放を確認する。

    Args:
        case: テストケース名。
        camera_id: OpenCVへ渡すカメラID。
        opened: Captureが開けるかどうか。
        error: 期待するエラーメッセージ。正常系ではNone。
        display_count: 表示を期待するフレーム数。
        monkeypatch: OpenCVと単調時計を置き換えるpytest fixture。

    Returns:
        なし。
    """
    capture = FakeCapture(opened=opened, fps=25.0, frames=[b"camera-frame"])
    fake_cv2 = FakeOpenCv(capture=capture, keys=[ord("q")])
    monkeypatch.setattr(io_main, "cv2", fake_cv2)
    monkeypatch.setattr(io_main.time, "perf_counter", FakeClock([0.0, 0.015, 0.1]))
    if error is None:
        io_main.run_capture(camera_id)
    else:
        with pytest.raises(OSError) as error_info:
            io_main.run_capture(camera_id)
        assert str(error_info.value) == error, case

    assert fake_cv2.input_sources == [camera_id], case
    assert len(fake_cv2.displayed_frames) == display_count, case
    assert capture.released, case
    assert fake_cv2.windows_destroyed, case
    assert fake_cv2.displayed_frames == [b"camera-frame"] * display_count, case


fps_cases = [
    ("正常系：25 FPS", 25.0, 40),
    ("境界：30 FPS", 30.0, 33),
    ("異常系：FPSが0", 0.0, 33),
    ("異常系：FPSがNaN", math.nan, 33),
]


playback_fps_cases = [
    ("未指定は入力 FPS", "", None),
    ("前後の空白のみは入力 FPS", "  ", None),
    ("整数 FPS", "10", 10.0),
    ("小数 FPS", " 2.5 ", 2.5),
    ("ゼロは不正", "0", ValueError),
    ("負数は不正", "-1", ValueError),
    ("文字列は不正", "slow", ValueError),
    ("無限大は不正", "inf", ValueError),
    ("NaN は不正", "nan", ValueError),
    ("待機時間が大きすぎる値は不正", "1e-320", ValueError),
]


@pytest.mark.parametrize("case,value,expected", playback_fps_cases, ids=[c[0] for c in playback_fps_cases])
def test_parse_video_playback_fps(case: str, value: str, expected: float | type[ValueError] | None) -> None:
    """再生 FPS の指定と無効な値を検証する。

    Args:
        case: ケース名。
        value: 環境変数の値。
        expected: 期待値または例外型。
    Returns:
        なし。
    """
    if expected is ValueError:
        with pytest.raises(ValueError, match="VIDEO_PLAYBACK_FPS"):
            io_main.parse_video_playback_fps(value)
    else:
        assert io_main.parse_video_playback_fps(value) == expected, case


capture_fps_cases = [
    ("動画に指定した FPS を使用", "video.mp4", 10.0, 100),
    ("動画の未指定時は入力 FPS", "video.mp4", None, 40),
    ("カメラには動画の FPS 指定を適用しない", 0, 10.0, 40),
]


main_fps_cases = [
    ("正の値を動画再生に渡す", "10", 0, 10.0),
    ("無効値で設定エラー", "0", 2, None),
]


@pytest.mark.parametrize("case,value,exit_code,expected_fps", main_fps_cases, ids=[c[0] for c in main_fps_cases])
def test_main_video_playback_fps(
    case: str, value: str, exit_code: int, expected_fps: float | None, monkeypatch: pytest.MonkeyPatch,
) -> None:
    """環境変数から再生 FPS が適用されることを確認する。

    Args:
        case: ケース名。
        value: 環境変数の値。
        exit_code: 期待する終了コード。
        expected_fps: Capture に渡す FPS。
        monkeypatch: 環境と入出力の差し替え。
    Returns:
        なし。
    """
    monkeypatch.setenv("INPUT_SOURCE", "video")
    monkeypatch.setenv("VIDEO_PATH", "video.mp4")
    monkeypatch.setenv("VIDEO_PLAYBACK_FPS", value)
    monkeypatch.setenv("ZENOH_LISTEN", "")
    monkeypatch.setenv("ZENOH_CONNECT", "")
    run = Mock()
    monkeypatch.setattr(io_main, "run_capture", run)
    assert io_main.main() == exit_code, case
    if exit_code == 0:
        assert run.call_args.args[-1] == expected_fps, case
    else:
        run.assert_not_called()


@pytest.mark.parametrize("case,source,override,delay", capture_fps_cases, ids=[c[0] for c in capture_fps_cases])
def test_run_capture_uses_video_playback_fps(
    case: str, source: str | int, override: float | None, delay: int, monkeypatch: pytest.MonkeyPatch,
) -> None:
    """動画だけに指定した再生 FPS を適用する。

    Args:
        case: ケース名。
        source: 動画パスまたはカメラ番号。
        override: 指定する FPS。
        delay: 期待するフレーム間隔。
        monkeypatch: OpenCV と表示の差し替え。
    Returns:
        なし。
    """
    capture = FakeCapture(opened=True, fps=25.0, frames=[])
    fake_cv2 = FakeOpenCv(capture, [])
    display = Mock()
    monkeypatch.setattr(io_main, "cv2", fake_cv2)
    monkeypatch.setattr(io_main, "display_frames", display)
    io_main.run_capture(source, playback_fps=override)
    assert display.call_args.args[1] == delay, case


@pytest.mark.parametrize("case,fps,expected_delay_ms", fps_cases, ids=[case[0] for case in fps_cases])
def test_get_frame_delay_ms(case: str, fps: float, expected_delay_ms: int) -> None:
    """有効・無効なFPSから表示待機時間を計算する。

    Args:
        case: テストケース名。
        fps: 入力FPS。
        expected_delay_ms: 期待する待機時間（ミリ秒）。

    Returns:
        なし。
    """
    assert io_main.get_frame_delay_ms(fps) == expected_delay_ms, case


frame_delay_cases = [
    ("正常系：処理時間を差し引く", 40, 15.0, 25),
    ("境界：処理時間と間隔が同じ", 40, 40.0, 1),
    ("境界：処理が間隔を超える", 40, 50.0, 1),
]


@pytest.mark.parametrize(
    "case,frame_delay_ms,elapsed_ms,expected_delay_ms",
    frame_delay_cases,
    ids=[case[0] for case in frame_delay_cases],
)
def test_get_remaining_frame_delay_ms(
    case: str, frame_delay_ms: int, elapsed_ms: float, expected_delay_ms: int
) -> None:
    """処理時間を差し引いた表示待機時間を確認する。

    Args:
        case: テストケース名。
        frame_delay_ms: 目標フレーム間隔（ミリ秒）。
        elapsed_ms: フレームの読み込み・表示にかかった時間。
        expected_delay_ms: 期待する残り待機時間。

    Returns:
        なし。
    """
    assert io_main.get_remaining_frame_delay_ms(frame_delay_ms, elapsed_ms) == expected_delay_ms, case


def test_display_frames_subtracts_processing_time(monkeypatch: pytest.MonkeyPatch) -> None:
    """フレーム表示後の待機から処理時間を差し引く。

    Args:
        monkeypatch: OpenCVと単調時計を置き換えるpytest fixture。

    Returns:
        なし。
    """
    capture = FakeCapture(opened=True, fps=25.0, frames=[b"frame-1"])
    fake_cv2 = FakeOpenCv(capture=capture, keys=[])
    monkeypatch.setattr(io_main, "cv2", fake_cv2)
    monkeypatch.setattr(io_main.time, "perf_counter", FakeClock([0.0, 0.015, 0.2]))

    io_main.display_frames(capture, frame_delay_ms=40)

    assert fake_cv2.wait_delays == [25]
    assert fake_cv2.displayed_frames == [b"frame-1"]


def test_display_frames_submits_capture_frame_to_publisher(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Capture画像を表示しながら指定Publisherへ渡す。

    Args:
        monkeypatch: OpenCV依存を置き換えるpytest fixture。

    Returns:
        なし。
    """
    capture = FakeCapture(opened=True, fps=25.0, frames=[b"frame-1"])
    fake_cv2 = FakeOpenCv(capture=capture, keys=[])
    monkeypatch.setattr(io_main, "cv2", fake_cv2)

    publisher = Mock()

    io_main.display_frames(
        capture,
        frame_delay_ms=40,
        frame_publisher=publisher,  # type: ignore[arg-type]
    )

    publisher.submit.assert_called_once_with(
        b"frame-1", source_time={"kind": "unknown"}, initial_bbox=(3, 3, 2, 2)
    )
    assert fake_cv2.displayed_frames == [b"frame-1"]


def test_main_closes_publishers_after_capture(monkeypatch: pytest.MonkeyPatch) -> None:
    """取得終了後に Publisher を生成と逆順で解放する。

    Args:
        monkeypatch: 環境変数と Publisher を置き換える fixture。

    Returns:
        なし。
    """
    monkeypatch.setenv(io_main.EnvironmentVariable.VIDEO_PATH, "video.mp4")
    monkeypatch.setenv(io_main.EnvironmentVariable.ZENOH_LISTEN, "tcp/0.0.0.0:7447")
    monkeypatch.setenv(io_main.EnvironmentVariable.ZENOH_CONNECT, "")
    zenoh_publisher = MagicMock()
    frame_publisher = MagicMock()
    reader = Mock()
    events = Mock()
    events.attach_mock(zenoh_publisher, "zenoh")
    events.attach_mock(frame_publisher, "frame")
    events.attach_mock(reader, "reader")
    events.attach_mock(Mock(), "capture")
    monkeypatch.setattr(io_main, "ZenohFramePublisher", Mock(return_value=zenoh_publisher))
    monkeypatch.setattr(io_main, "AnnotatedFramePublisher", Mock(return_value=frame_publisher))
    monkeypatch.setattr(io_main, "TrackingResultReader", Mock(return_value=reader))
    monkeypatch.setattr(io_main, "run_capture", events.capture)

    assert io_main.main() == io_main.ExitCode.SUCCESS
    args = events.capture.call_args.args
    assert args[:3] == ("video.mp4", frame_publisher.__enter__.return_value, None)
    assert isinstance(args[3], io_main.TrackingDisplay)
    reader.start.assert_called_once_with()
    reader.close.assert_called_once_with()
    frame_publisher.__exit__.assert_called_once_with(frame_publisher, None, None, None)
    zenoh_publisher.__exit__.assert_called_once_with(zenoh_publisher, None, None, None)
    assert events.mock_calls.index(call.frame.__exit__(frame_publisher, None, None, None)) < events.mock_calls.index(
        call.zenoh.__exit__(zenoh_publisher, None, None, None)
    )
    assert events.mock_calls.index(call.reader.close()) < events.mock_calls.index(
        call.zenoh.__exit__(zenoh_publisher, None, None, None)
    )


def test_main_keeps_capture_running_when_zenoh_startup_fails(
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Zenoh開始失敗時もIO_ENVのCaptureと表示を続ける。

    Args:
        monkeypatch: 環境変数と外部依存を置き換えるpytest fixture。
        caplog: 初期化失敗ログを確認するpytest fixture。

    Returns:
        なし。
    """
    monkeypatch.setenv(io_main.EnvironmentVariable.VIDEO_PATH, "video.mp4")
    monkeypatch.setenv(io_main.EnvironmentVariable.ZENOH_LISTEN, "tcp/0.0.0.0:7447")
    monkeypatch.setenv(io_main.EnvironmentVariable.ZENOH_CONNECT, "")
    capture = FakeCapture(opened=True, fps=25.0, frames=[b"frame-1"])
    fake_cv2 = FakeOpenCv(capture=capture, keys=[])
    monkeypatch.setattr(io_main, "cv2", fake_cv2)
    monkeypatch.setattr(
        io_main,
        "ZenohFramePublisher",
        Mock(side_effect=RuntimeError("Zenoh unavailable")),
    )

    exit_code = io_main.main()

    assert exit_code == io_main.ExitCode.SUCCESS
    assert fake_cv2.displayed_frames == [b"frame-1"]
    assert "Zenoh Publisherを開始できない" in caplog.text


main_cases = [
    ("正常系：動画を表示", "video.mp4", True, 0),
    ("異常系：動画パス未指定", "", True, 2),
    ("異常系：動画を開けない", "video.mp4", False, 1),
]


@pytest.mark.parametrize(
    "case,video_path,opened,expected_exit_code",
    main_cases,
    ids=[case[0] for case in main_cases],
)
def test_main_exit_code(
    case: str,
    video_path: str,
    opened: bool,
    expected_exit_code: int,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """環境変数に応じたエントリーポイントの終了コードを確認する。

    Args:
        case: テストケース名。
        video_path: 環境変数に設定する動画パス。
        opened: Captureが開けるかどうか。
        expected_exit_code: 期待する終了コード。
        monkeypatch: 環境変数とOpenCV依存を置き換えるpytest fixture。
        caplog: エラー出力を確認するpytest fixture。

    Returns:
        なし。
    """
    monkeypatch.setenv(io_main.EnvironmentVariable.VIDEO_PATH, video_path)
    monkeypatch.setenv(io_main.EnvironmentVariable.INPUT_SOURCE, io_main.InputSource.VIDEO)
    capture = FakeCapture(opened=opened, fps=25.0, frames=[b"frame-1"])
    fake_cv2 = FakeOpenCv(capture=capture, keys=[ord("q")])
    monkeypatch.setattr(io_main, "cv2", fake_cv2)

    exit_code = io_main.main()

    assert exit_code == expected_exit_code, case
    if expected_exit_code == 1:
        assert "動画を開けません" in caplog.text, case
    if expected_exit_code == 2:
        assert "VIDEO_PATHを指定してください" in caplog.text, case


def test_main_uses_camera_id_from_environment(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """カメラ入力設定で環境変数のIDをOpenCVへ渡す。

    Args:
        monkeypatch: 環境変数とOpenCV依存を置き換えるpytest fixture。

    Returns:
        なし。
    """
    monkeypatch.setenv(io_main.EnvironmentVariable.INPUT_SOURCE, io_main.InputSource.CAMERA)
    monkeypatch.setenv(io_main.EnvironmentVariable.CAMERA_ID, "2")
    capture = FakeCapture(opened=True, fps=25.0, frames=[b"camera-frame"])
    fake_cv2 = FakeOpenCv(capture=capture, keys=[ord("q")])
    monkeypatch.setattr(io_main, "cv2", fake_cv2)
    monkeypatch.setattr(io_main.time, "perf_counter", FakeClock([0.0, 0.015, 0.1]))

    exit_code = io_main.main()

    assert exit_code == 0
    assert fake_cv2.input_sources == [2]
    assert len(fake_cv2.displayed_frames) == 1
    assert capture.released
    assert fake_cv2.windows_destroyed


camera_configuration_cases = [
    ("異常系：カメラIDが整数ではない", "invalid", "CAMERA_ID"),
    ("異常系：カメラIDが負数", "-1", "CAMERA_ID"),
]


@pytest.mark.parametrize(
    "case,camera_id,error_text",
    camera_configuration_cases,
    ids=[case[0] for case in camera_configuration_cases],
)
def test_main_rejects_invalid_camera_id(
    case: str,
    camera_id: str,
    error_text: str,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """整数でないIDまたは負のIDをCapture前に拒否する。

    Args:
        case: テストケース名。
        camera_id: 環境変数へ設定する不正なカメラID。
        error_text: ログに含める設定名。
        monkeypatch: 環境変数とOpenCV依存を置き換えるpytest fixture。
        caplog: エラー出力を確認するpytest fixture。

    Returns:
        なし。
    """
    monkeypatch.setenv(io_main.EnvironmentVariable.INPUT_SOURCE, io_main.InputSource.CAMERA)
    monkeypatch.setenv(io_main.EnvironmentVariable.CAMERA_ID, camera_id)
    capture = FakeCapture(opened=True, fps=25.0, frames=[])
    fake_cv2 = FakeOpenCv(capture=capture, keys=[])
    monkeypatch.setattr(io_main, "cv2", fake_cv2)

    exit_code = io_main.main()

    assert exit_code == 2, case
    assert fake_cv2.input_sources == [], case
    assert error_text in caplog.text, case


def test_main_rejects_unknown_input_source(
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """未対応の映像入力方式をCapture前に拒否する。

    Args:
        monkeypatch: 環境変数とOpenCV依存を置き換えるpytest fixture。
        caplog: エラー出力を確認するpytest fixture。

    Returns:
        なし。
    """
    monkeypatch.setenv(io_main.EnvironmentVariable.INPUT_SOURCE, "microphone")
    capture = FakeCapture(opened=True, fps=25.0, frames=[])
    fake_cv2 = FakeOpenCv(capture=capture, keys=[])
    monkeypatch.setattr(io_main, "cv2", fake_cv2)

    exit_code = io_main.main()

    assert exit_code == 2
    assert fake_cv2.input_sources == []
    assert "INPUT_SOURCE" in caplog.text


input_source_cases = [
    ("正常系：動画パスの前後空白を除いて解決", " video ", " video.mp4 ", "0", "video.mp4", None),
    ("正常系：列挙体のカメラ入力を整数IDに変換", io_main.InputSource.CAMERA, "", " 2 ", 2, None),
    ("異常系：動画パスが空", "video", "  ", "0", None, "VIDEO_PATH"),
    ("異常系：カメラIDが整数ではない", "camera", "", "invalid", None, "CAMERA_ID"),
    ("異常系：カメラIDが負数", "camera", "", "-1", None, "CAMERA_ID"),
    ("異常系：未対応の入力方式", "microphone", "", "0", None, "INPUT_SOURCE"),
]


@pytest.mark.parametrize(
    "case,input_mode,video_path,camera_id_text,expected_source,error_setting",
    input_source_cases,
    ids=[case[0] for case in input_source_cases],
)
def test_resolve_input_source(
    case: str,
    input_mode: str,
    video_path: str,
    camera_id_text: str,
    expected_source: str | int | None,
    error_setting: str | None,
) -> None:
    """入力設定をOpenCV用のパスまたは整数IDへ変換する。異常設定も検証する。

    Args:
        case: テストケース名。
        input_mode: 入力方式の設定。
        video_path: 動画パスの設定。
        camera_id_text: カメラIDの設定文字列。
        expected_source: 正常系で期待する入力元。
        error_setting: 異常系でエラーに含まれる設定名。正常系ではNone。

    Returns:
        なし。
    """
    if error_setting is not None:
        with pytest.raises(ValueError) as error_info:
            io_main.resolve_input_source(input_mode, video_path, camera_id_text)
        assert error_setting in str(error_info.value), case
        return

    assert io_main.resolve_input_source(input_mode, video_path, camera_id_text) == expected_source, case
