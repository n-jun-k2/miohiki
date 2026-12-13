"""IO_ENV の列挙体。"""

from enum import IntEnum, StrEnum

class PublisherSetting(IntEnum):
    """Publisherの上限、符号化品質、再生成待ち時間。"""

    QUEUE_CAPACITY = 2
    JPEG_QUALITY = 85
    MAXIMUM_QUEUE_CAPACITY = 2
    MINIMUM_QUEUE_CAPACITY = 1
    SHUTDOWN_TIMEOUT_SECONDS = 1
    INITIAL_RETRY_DELAY_SECONDS = 1
    MAXIMUM_RETRY_DELAY_SECONDS = 8


class PublisherState(StrEnum):
    """Publisherワーカーが扱うキュー指示。"""

    STOP = "stop"


class ImageEncodingParameter(IntEnum):
    """OpenCV JPEG encoderに渡す固定パラメーター数。"""

    QUALITY_ARGUMENT_COUNT = 2


class FrameSequenceLimit(IntEnum):
    """session内フレーム連番の最大値。"""

    UINT64_MAX = (1 << 64) - 1


class RetryDelayLimit(IntEnum):
    """Publisher再生成待ち時間を増やす倍率。"""

    MULTIPLIER = 2


class FrameEncoding(StrEnum):
    """Publisherが配信する画像符号化名。"""

    JPEG = ".jpg"


class SourceTimeKind(StrEnum):
    """フレームmetadataが識別するsource timeのdomain。"""

    CAPTURE_UTC = "capture_utc"
    MEDIA_PTS = "media_pts"
    DEVICE_CLOCK = "device_clock"
    UNKNOWN = "unknown"
