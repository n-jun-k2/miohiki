"""Zenoh 画像配信のキー、形式、経路情報、および制約値。"""

from enum import IntEnum, StrEnum

class AnnotatedFrameKey(StrEnum):
    """画像フレームを配信する Zenoh キーの接頭辞。"""

    PREFIX = "miohiki/io-env/annotated-frames/v1"


class InitialBboxKey(StrEnum):
    """初期 BBOX の配信先。"""

    PREFIX = "miohiki/io-env/initial-bbox/v1"


class FrameIdentity(StrEnum):
    """固定のIO_ENV画像stream identity。"""

    IO_ENV = "io-env"
    VIDEO = "video"
    VIEWER = "viewer"


class FrameEncoding(StrEnum):
    """JPEG SampleのZenoh encoding。"""

    JPEG = "image/jpeg"


class OverlayProfile(StrEnum):
    """Sample画像の描画状態。"""

    BBOX_AND_TRACK_ID = "bbox+track_id"
    RAW_FRAME = "raw"


class PathService(StrEnum):
    """path eventに記録する論理サービス名。"""

    IO_ENV = "io_env"


class PathAction(StrEnum):
    """IO_ENVがpathへ記録するイベント。"""

    PUBLISH = "publish"


class ZenohSetting(IntEnum):
    """Wire contractとZenoh設定の固定上限。"""

    SCHEMA_VERSION = 1
    MAXIMUM_IDENTIFIER_CHARACTERS = 64
    MAXIMUM_PATH_EVENTS = 32
    MAXIMUM_PATH_BYTES = 5 * 1024
    INITIAL_PATH_EVENT_COUNT = 1
    UINT64_MAX = (1 << 64) - 1


class TimestampFormat(StrEnum):
    """契約で使用するUTC RFC3339 timestampの固定要素。"""

    UTC_SUFFIX = "Z"
    RFC3339_UTC_PATTERN = (
        r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}"
        r"(?:\.\d+)?Z$"
    )
