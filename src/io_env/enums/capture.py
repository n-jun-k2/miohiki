"""IO_ENV の列挙体。"""

from enum import IntEnum, StrEnum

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
    MAXIMUM_DELAY_MS = 2_147_483_647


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
    VIDEO_PLAYBACK_FPS = "VIDEO_PLAYBACK_FPS"
    CAMERA_ID = "CAMERA_ID"
    ZENOH_LISTEN = "ZENOH_LISTEN"
    ZENOH_CONNECT = "ZENOH_CONNECT"
    BBOX_X = "BBOX_X"
    BBOX_Y = "BBOX_Y"
    BBOX_WIDTH = "BBOX_WIDTH"
    BBOX_HEIGHT = "BBOX_HEIGHT"
