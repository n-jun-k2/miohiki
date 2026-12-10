"""IO_ENVの映像フレームをZenohへ非同期配信する。"""

from __future__ import annotations

import logging
import queue
import threading
from copy import deepcopy
from dataclasses import dataclass
from enum import IntEnum, StrEnum
from typing import Literal, NotRequired, Protocol, TypeAlias, TypedDict

import cv2
import numpy as np


LOGGER = logging.getLogger(__name__)


class PublisherSetting(IntEnum):
    """Publisherの上限と画像符号化品質。"""

    QUEUE_CAPACITY = 2
    JPEG_QUALITY = 85
    MAXIMUM_QUEUE_CAPACITY = 2
    MINIMUM_QUEUE_CAPACITY = 1
    SHUTDOWN_TIMEOUT_SECONDS = 1


class PublisherState(StrEnum):
    """Publisherワーカーが扱うキュー指示。"""

    STOP = "stop"


class ImageEncodingParameter(IntEnum):
    """OpenCV JPEG encoderに渡す固定パラメーター数。"""

    QUALITY_ARGUMENT_COUNT = 2


class FrameSequenceLimit(IntEnum):
    """session内フレーム連番の最大値。"""

    UINT64_MAX = (1 << 64) - 1


class FrameEncoding(StrEnum):
    """Publisherが配信する画像符号化名。"""

    JPEG = ".jpg"


class SourceTimeKind(StrEnum):
    """フレームmetadataが識別するsource timeのdomain。"""

    CAPTURE_UTC = "capture_utc"
    MEDIA_PTS = "media_pts"
    DEVICE_CLOCK = "device_clock"
    UNKNOWN = "unknown"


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


class FrameImage(Protocol):
    """OpenCVに渡せる画像の最小型。"""

    def __array__(self) -> np.ndarray:
        """OpenCV向け配列表現を返す。

        Args:
            なし。

        Returns:
            画像画素配列。
        """
        ...


@dataclass(frozen=True)
class PublishedFrame:
    """符号化済みフレームと基本識別情報。"""

    frame_seq: int
    source_time: SourceTime
    jpeg_payload: bytes
    width_px: int
    height_px: int


class FramePublisher(Protocol):
    """配信契約に依存しない送信先の境界。"""

    def publish(self, frame: PublishedFrame) -> None:
        """符号化済みフレームを送信先へ渡す。

        Args:
            frame: JPEG画像と内部sequence・source_time。

        Returns:
            なし。
        """
        ...


class AnnotatedFramePublisher:
    """有界キューでIO_ENVフレームを送信するワーカー。"""

    def __init__(
        self,
        *,
        publisher: FramePublisher,
        queue_capacity: int = PublisherSetting.QUEUE_CAPACITY,
    ) -> None:
        """Publisherを初期化する。

        Args:
            publisher: Zenoh publisher等のSample送信先。
            queue_capacity: キューに保持する最大フレーム数。

        Returns:
            なし。
        """
        if (
            queue_capacity < PublisherSetting.MINIMUM_QUEUE_CAPACITY
            or queue_capacity > PublisherSetting.MAXIMUM_QUEUE_CAPACITY
        ):
            raise ValueError("queue_capacityは1から2の範囲で指定してください")

        self._publisher = publisher
        self._queue: queue.Queue[PublishedFrame | PublisherState] = queue.Queue(
            maxsize=queue_capacity
        )
        self._worker = threading.Thread(
            target=self._publish_pending_frames,
            name="io-env-zenoh-publisher",
            daemon=True,
        )
        self._next_frame_seq = 0
        self._dropped_frames = 0
        self._lock = threading.Lock()
        self._submit_lock = threading.Lock()
        self._lifecycle_lock = threading.Lock()
        self._running = False
        self._closed = False
        self._started = False

    def __enter__(self) -> AnnotatedFramePublisher:
        """コンテキスト開始時に送信ワーカーを起動する。

        Args:
            なし。

        Returns:
            初期化済みのPublisher。
        """
        self.start()
        return self

    def __exit__(
        self,
        exception_type: type[BaseException] | None,
        exception: BaseException | None,
        traceback: object | None,
    ) -> None:
        """コンテキスト終了時に送信ワーカーを解放する。

        Args:
            exception_type: 発生した例外の型。
            exception: 発生した例外。
            traceback: 発生箇所のトレースバック。

        Returns:
            なし。
        """
        self.close()

    @property
    def dropped_frames(self) -> int:
        """符号化、キュー、shutdown、送信失敗でdropした数を返す。

        Args:
            なし。

        Returns:
            破棄済みフレームの累計。
        """
        with self._lock:
            return self._dropped_frames

    def start(self) -> None:
        """送信ワーカーを開始する。

        Args:
            なし。

        Returns:
            なし。
        """
        with self._lifecycle_lock:
            if self._running:
                return
            if self._closed:
                raise RuntimeError("終了済みPublisherは再開できません")
            if self._started:
                raise RuntimeError("Publisher workerは一度だけ開始できます")
            self._running = True
            self._started = True
            self._worker.start()

    def submit(
        self,
        frame: FrameImage,
        *,
        source_time: SourceTime,
    ) -> bool:
        """IO_ENVフレームをJPEG化してキューへ追加する。

        Args:
            frame: BBOXとTrack IDの描画が完了したフレーム。
            source_time: Issue #18契約に従うdomain付きsource時刻。

        Returns:
            キューへ追加した場合はTrue。JPEG失敗・満杯時はdropとしてFalse。
        """
        with self._lifecycle_lock:
            if self._closed or not self._running:
                raise RuntimeError("開始前または終了後のPublisherへは送信できません")
            with self._submit_lock:
                return self._submit_ordered(frame, source_time=source_time)

    def _submit_ordered(self, frame: FrameImage, *, source_time: SourceTime) -> bool:
        """複数producerのsubmitを連番順に符号化してキューへ追加する。

        Args:
            frame: IO_ENVから取得した画像フレーム。
            source_time: Issue #18契約に従うdomain付きsource時刻。

        Returns:
            キューへ追加した場合はTrue。
        """
        with self._lock:
            if self._next_frame_seq > FrameSequenceLimit.UINT64_MAX:
                raise OverflowError("frame_seqがuint64上限に達しました")
            frame_seq = self._next_frame_seq
            self._next_frame_seq += 1
        image = np.asarray(frame)
        if image.ndim not in (2, 3) or image.shape[0] <= 0 or image.shape[1] <= 0:
            LOGGER.error("フレームの次元が不正です: seq=%s", frame_seq)
            self._increment_dropped_frames()
            return False

        encoded, jpeg = cv2.imencode(
            FrameEncoding.JPEG, image, self._encoding_parameters()
        )
        if not encoded:
            LOGGER.error("フレームをJPEGへ変換できません: seq=%s", frame_seq)
            self._increment_dropped_frames()
            return False

        frame_record = PublishedFrame(
            frame_seq=frame_seq,
            source_time=deepcopy(source_time),
            jpeg_payload=jpeg.tobytes(),
            width_px=int(image.shape[1]),
            height_px=int(image.shape[0]),
        )
        try:
            self._queue.put_nowait(frame_record)
        except queue.Full:
            self._increment_dropped_frames()
            LOGGER.warning("配信キューが満杯のためフレームを破棄: seq=%s", frame_seq)
            return False
        return True

    def _encoding_parameters(self) -> list[int]:
        """JPEG encoderに品質指定を渡す。

        Args:
            なし。

        Returns:
            encoderへ渡す品質のキーと値。
        """
        return [cv2.IMWRITE_JPEG_QUALITY, PublisherSetting.JPEG_QUALITY]

    def _increment_dropped_frames(self) -> None:
        """配信できなかった画像の数を増やす。

        Args:
            なし。

        Returns:
            なし。
        """
        with self._lock:
            self._dropped_frames += 1

    def close(self) -> None:
        """queueを終了し、満杯なら未送信frameをdropしてworkerを止める。

        Args:
            なし。

        Returns:
            なし。
        """
        with self._lifecycle_lock:
            if not self._running:
                return
            if not self._closed:
                self._closed = True
                with self._submit_lock:
                    while True:
                        try:
                            self._queue.put_nowait(PublisherState.STOP)
                            break
                        except queue.Full:
                            try:
                                dropped_frame = self._queue.get_nowait()
                            except queue.Empty:
                                continue
                            if isinstance(dropped_frame, PublishedFrame):
                                self._increment_dropped_frames()
        self._worker.join(timeout=PublisherSetting.SHUTDOWN_TIMEOUT_SECONDS)
        if self._worker.is_alive():
            LOGGER.warning("Publisher worker終了がtimeoutしました")
            raise TimeoutError("Publisher workerが1秒以内に終了しませんでした")
        self._running = False

    def _publish_pending_frames(self) -> None:
        """キュー内Sampleを順に送信する。

        Args:
            なし。

        Returns:
            なし。
        """
        while True:
            frame_record = self._queue.get()
            if frame_record is PublisherState.STOP:
                return

            try:
                self._publisher.publish(frame_record)
            except Exception:
                self._increment_dropped_frames()
                LOGGER.exception(
                    "Zenohへのフレーム送信に失敗しました: seq=%s",
                    frame_record.frame_seq,
                )
