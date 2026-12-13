"""Zenoh 画像ビューアーの環境変数と表示設定。"""

from enum import IntEnum, StrEnum

class ViewerSetting(IntEnum):
    """受信表示の固定待機時間。"""

    IDLE_WAIT_MILLISECONDS = 10
    KEY_CODE_MASK = 0xFF


class ViewerKey(IntEnum):
    """Viewerで受け付ける終了キー。"""

    QUIT = ord("q")


class ViewerEnvironment(StrEnum):
    """Viewerが読み取る環境変数名。"""

    CONNECT_ENDPOINT = "ZENOH_CONNECT"


class ViewerWindow(StrEnum):
    """受信画像を表示するウィンドウ名。"""

    IMAGE = "IO_ENV image from Zenoh"
