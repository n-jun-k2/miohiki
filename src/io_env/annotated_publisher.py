"""IO_ENVの描画済みフレームをZenohへ非同期配信する。"""

from __future__ import annotations

import logging
import queue
import threading
import time
from copy import deepcopy
from dataclasses import dataclass
from enum import IntEnum, StrEnum
from typing import Callable, Literal, NotRequired, Protocol, TypeAlias, TypedDict

import cv2
import numpy as np


LOGGER = logging.getLogger(__name__)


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


@dataclass(frozen=True)
class PendingFrame:
    """workerでJPEG化する未符号化フレーム。"""

    frame_seq: int
    source_time: SourceTime
    image: np.ndarray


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
    """有界キューで描画済みフレームを送信するワーカー。"""

    def __init__(
        self,
        *,
        publisher: FramePublisher | None = None,
        publisher_factory: Callable[[], FramePublisher] | None = None,
        queue_capacity: int = PublisherSetting.QUEUE_CAPACITY,
    ) -> None:
        """Publisherを初期化する。

        Args:
            publisher: 既に生成済みのSample送信先。
            publisher_factory: workerで遅延生成するPublisher factory。
            queue_capacity: キューに保持する最大フレーム数。

        Returns:
            なし。
        """
        if (
            queue_capacity < PublisherSetting.MINIMUM_QUEUE_CAPACITY
            or queue_capacity > PublisherSetting.MAXIMUM_QUEUE_CAPACITY
        ):
            raise ValueError("queue_capacityは1から2の範囲で指定してください")
        if (publisher is None) == (publisher_factory is None):
            raise ValueError("publisherまたはpublisher_factoryの一方を指定してください")

        self._publisher = publisher
        self._publisher_factory = publisher_factory
        self._queue: queue.Queue[PendingFrame | PublisherState] = queue.Queue(
            maxsize=queue_capacity
        )
        self._worker = threading.Thread(
            target=self._publish_pending_frames,
            name="io-env-zenoh-publisher",
            daemon=True,
        )
        self._next_frame_seq = 0
        self._dropped_frames = 0
        self._encoding_failures = 0
        self._publisher_init_failures = 0
        self._publish_failures = 0
        self._publisher_close_failures = 0
        self._successful_send_calls = 0
        self._retry_delay_seconds = PublisherSetting.INITIAL_RETRY_DELAY_SECONDS
        self._retry_after = 0.0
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

    @property
    def encoding_failures(self) -> int:
        """画像準備・JPEG符号化に失敗したフレーム数を返す。

        Args:
            なし。

        Returns:
            符号化失敗数。
        """
        with self._lock:
            return self._encoding_failures

    @property
    def publisher_init_failures(self) -> int:
        """Publisher factory生成に失敗した回数を返す。

        Args:
            なし。

        Returns:
            初期化失敗数。
        """
        with self._lock:
            return self._publisher_init_failures

    @property
    def publish_failures(self) -> int:
        """送信APIが例外を返した回数を返す。

        Args:
            なし。

        Returns:
            送信失敗数。
        """
        with self._lock:
            return self._publish_failures

    @property
    def publisher_close_failures(self) -> int:
        """Publisher解放に失敗した回数を返す。

        Args:
            なし。

        Returns:
            解放失敗数。
        """
        with self._lock:
            return self._publisher_close_failures

    @property
    def successful_send_calls(self) -> int:
        """送信APIが例外なく戻った回数を返す。

        配信確認応答の数ではありません。

        Args:
            なし。

        Returns:
            成功した送信API呼び出し数。
        """
        with self._lock:
            return self._successful_send_calls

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
        """描画済みフレームをcopyし、有界queueへ追加する。

        Args:
            frame: BBOXとTrack IDの描画が完了したフレーム。
            source_time: Issue #18契約に従うdomain付きsource時刻。

        Returns:
            キューへ追加した場合はTrue。入力不正・満杯時はFalse。送信成功や配達確認を意味しない。
        """
        with self._lifecycle_lock:
            if self._closed or not self._running:
                raise RuntimeError("開始前または終了後のPublisherへは送信できません")
            with self._submit_lock:
                return self._submit_ordered(frame, source_time=source_time)

    def _submit_ordered(self, frame: FrameImage, *, source_time: SourceTime) -> bool:
        """複数producerのsubmitを連番順にcopyしてキューへ追加する。

        Args:
            frame: copyする描画済みフレーム。
            source_time: Issue #18契約に従うdomain付きsource時刻。

        Returns:
            キューへ追加した場合はTrue。
        """
        with self._lock:
            if self._next_frame_seq > FrameSequenceLimit.UINT64_MAX:
                raise OverflowError("frame_seqがuint64上限に達しました")
            frame_seq = self._next_frame_seq
            self._next_frame_seq += 1
        try:
            image = np.asarray(frame)
            if image.ndim not in (2, 3) or image.shape[0] <= 0 or image.shape[1] <= 0:
                raise ValueError("フレームの次元が不正です")
            image_copy = image.copy()
            copied_source_time = deepcopy(source_time)
        except Exception:
            self._increment_encoding_failures()
            self._increment_dropped_frames()
            LOGGER.exception("フレームをqueue用に準備できません: seq=%s", frame_seq)
            return False

        frame_record = PendingFrame(
            frame_seq=frame_seq,
            source_time=copied_source_time,
            image=image_copy,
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
                            if isinstance(dropped_frame, PendingFrame):
                                self._increment_dropped_frames()
            elif self._worker.is_alive():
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
                            if isinstance(dropped_frame, PendingFrame):
                                self._increment_dropped_frames()
        self._worker.join(timeout=PublisherSetting.SHUTDOWN_TIMEOUT_SECONDS)
        if self._worker.is_alive():
            LOGGER.warning("Publisher worker終了がtimeoutしました")
            raise TimeoutError("Publisher workerが1秒以内に終了しませんでした")
        self._running = False

    def _publish_pending_frames(self) -> None:
        """queue内frameを符号化し、障害間隔を守って送信する。

        Args:
            なし。

        Returns:
            なし。
        """
        while True:
            frame_record = self._queue.get()
            if frame_record is PublisherState.STOP:
                self._close_owned_publisher()
                return

            if self._retry_is_waiting():
                self._increment_dropped_frames()
                continue
            encoded_frame = self._encode_frame(frame_record)
            if encoded_frame is None:
                continue
            if not self._ensure_publisher(frame_record.frame_seq):
                continue

            try:
                self._publisher.publish(encoded_frame)
            except Exception:
                self._increment_publish_failures()
                self._increment_dropped_frames()
                LOGGER.exception(
                    "Zenohへの送信API呼び出しに失敗しました: seq=%s",
                    frame_record.frame_seq,
                )
                if self._publisher_factory is not None:
                    self._close_owned_publisher()
                self._schedule_retry()
                continue
            self._increment_successful_send_calls()
            self._reset_retry()

    def _encode_frame(self, pending_frame: PendingFrame) -> PublishedFrame | None:
        """worker上でpending frameをJPEGへ符号化する。

        Args:
            pending_frame: queueから取り出した未符号化frame。

        Returns:
            符号化済みframe。失敗時はNone。
        """
        try:
            encoded, jpeg = cv2.imencode(
                FrameEncoding.JPEG,
                pending_frame.image,
                self._encoding_parameters(),
            )
            if not encoded:
                raise ValueError("JPEG encoderが失敗を返しました")
            return PublishedFrame(
                frame_seq=pending_frame.frame_seq,
                source_time=pending_frame.source_time,
                jpeg_payload=jpeg.tobytes(),
                width_px=int(pending_frame.image.shape[1]),
                height_px=int(pending_frame.image.shape[0]),
            )
        except Exception:
            self._increment_encoding_failures()
            self._increment_dropped_frames()
            LOGGER.exception("フレームをJPEGへ符号化できません: seq=%s", pending_frame.frame_seq)
            return None

    def _ensure_publisher(self, frame_seq: int) -> bool:
        """未初期化Publisherをworker上で生成する。

        Args:
            frame_seq: Publisher初期化を必要とするframe sequence。

        Returns:
            Publisherが利用可能な場合はTrue。
        """
        if self._publisher is not None:
            return True
        if self._publisher_factory is None:
            self._increment_dropped_frames()
            LOGGER.error("Publisherがありません: seq=%s", frame_seq)
            return False
        try:
            self._publisher = self._publisher_factory()
        except Exception:
            self._increment_publisher_init_failures()
            self._increment_dropped_frames()
            LOGGER.exception("Zenoh Publisher初期化に失敗しました: seq=%s", frame_seq)
            self._schedule_retry()
            return False
        return True

    def _retry_is_waiting(self) -> bool:
        """再生成backoff中か確認する。

        Args:
            なし。

        Returns:
            再試行時刻前ならTrue。
        """
        return time.monotonic() < self._retry_after

    def _schedule_retry(self) -> None:
        """次のPublisher生成を指数backoff後まで遅らせる。

        Args:
            なし。

        Returns:
            なし。
        """
        self._retry_after = time.monotonic() + self._retry_delay_seconds
        self._retry_delay_seconds = min(
            self._retry_delay_seconds * RetryDelayLimit.MULTIPLIER,
            PublisherSetting.MAXIMUM_RETRY_DELAY_SECONDS,
        )

    def _reset_retry(self) -> None:
        """送信API成功後に再生成backoffを初期状態へ戻す。

        Args:
            なし。

        Returns:
            なし。
        """
        self._retry_delay_seconds = PublisherSetting.INITIAL_RETRY_DELAY_SECONDS
        self._retry_after = 0.0

    def _close_owned_publisher(self) -> None:
        """factoryが生成したPublisherをworker上でbest-effort解放する。

        Args:
            なし。

        Returns:
            なし。
        """
        publisher = self._publisher
        self._publisher = None
        if publisher is None or self._publisher_factory is None:
            return
        close_publisher = getattr(publisher, "close", None)
        if close_publisher is None:
            return
        try:
            close_publisher()
        except Exception:
            self._increment_publisher_close_failures()
            LOGGER.exception("Zenoh Publisherの解放に失敗しました")

    def _increment_encoding_failures(self) -> None:
        """符号化または入力frame準備失敗数を増やす。

        Args:
            なし。

        Returns:
            なし。
        """
        with self._lock:
            self._encoding_failures += 1

    def _increment_publisher_init_failures(self) -> None:
        """Publisher初期化失敗数を増やす。

        Args:
            なし。

        Returns:
            なし。
        """
        with self._lock:
            self._publisher_init_failures += 1

    def _increment_publish_failures(self) -> None:
        """送信API失敗数を増やす。

        Args:
            なし。

        Returns:
            なし。
        """
        with self._lock:
            self._publish_failures += 1

    def _increment_publisher_close_failures(self) -> None:
        """Publisher解放失敗数を増やす。

        Args:
            なし。

        Returns:
            なし。
        """
        with self._lock:
            self._publisher_close_failures += 1

    def _increment_successful_send_calls(self) -> None:
        """成功して戻った送信API呼び出し数を増やす。

        Args:
            なし。

        Returns:
            なし。
        """
        with self._lock:
            self._successful_send_calls += 1
