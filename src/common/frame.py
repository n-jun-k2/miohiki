"""フレームと入力時刻の共通型。"""

from dataclasses import dataclass
from typing import Literal, NotRequired, TypeAlias, TypedDict

from common.bbox import BoundingBox


class TimeBase(TypedDict):
    """PTSやdevice tickを秒へ換算する整数比。"""

    num: int
    den: int


class ClockSync(TypedDict):
    """source clockのUTC同期状態と誤差。"""

    state: Literal["synced", "unsynced", "unknown"]
    uncertainty_ns: int


class CaptureUtcSourceTime(TypedDict):
    """sourceが実capture UTCを提供する場合の時刻。"""

    kind: Literal["capture_utc"]
    timestamp: str
    clock_sync: NotRequired[ClockSync]


class MediaPtsSourceTime(TypedDict):
    """動画sourceのpresentation timestamp。"""

    kind: Literal["media_pts"]
    ticks: int
    time_base: TimeBase
    provenance: Literal["measured", "derived"]
    clock_sync: NotRequired[ClockSync]


class DeviceClockSourceTime(TypedDict):
    """UTCへ変換できないdevice clockの時刻。"""

    kind: Literal["device_clock"]
    ticks: int
    clock_id: str
    time_base: TimeBase
    clock_sync: NotRequired[ClockSync]


class UnknownSourceTime(TypedDict):
    """source timeが提供されない場合の値。"""

    kind: Literal["unknown"]


SourceTime: TypeAlias = (
    CaptureUtcSourceTime
    | MediaPtsSourceTime
    | DeviceClockSourceTime
    | UnknownSourceTime
)


@dataclass(frozen=True)
class PublishedFrame:
    """符号化済みフレームと基本識別情報。"""

    frame_seq: int
    source_time: SourceTime
    jpeg_payload: bytes
    width_px: int
    height_px: int
    initial_bbox: BoundingBox | None = None
