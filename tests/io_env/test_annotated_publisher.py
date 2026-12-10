"""IO_ENVの非同期フレームPublisherのテスト。"""

from __future__ import annotations

import threading
import time

import cv2
import numpy as np
import pytest

from io_env.annotated_publisher import (
    AnnotatedFramePublisher,
    PublishedFrame,
    PublisherSetting,
    UnknownSourceTime,
)
from io_env.frame_store import LatestFrameStore


class MemoryPublisher:
    """送信結果を記録するテスト用Publisher。"""

    def __init__(self) -> None:
        """送信結果一覧を初期化する。

        Args:
            なし。

        Returns:
            なし。
        """
        self.samples: list[PublishedFrame] = []
        self.samples_updated = threading.Event()

    def publish(self, frame: PublishedFrame) -> None:
        """送信フレームを記録する。

        Args:
            frame: 符号化済みフレーム。

        Returns:
            なし。
        """
        self.samples.append(frame)
        self.samples_updated.set()


class BlockingPublisher(MemoryPublisher):
    """キューの境界をテストするため送信を止めるPublisher。"""

    def __init__(self) -> None:
        """送信開始通知と解除イベントを初期化する。

        Args:
            なし。

        Returns:
            なし。
        """
        super().__init__()
        self.started = threading.Event()
        self.release = threading.Event()
        self.samples_updated = threading.Event()

    def publish(self, frame: PublishedFrame) -> None:
        """送信完了を外部イベントまで待機する。

        Args:
            frame: 符号化済みフレーム。

        Returns:
            なし。
        """
        self.started.set()
        self.release.wait()
        super().publish(frame)
        self.samples_updated.set()


class FailingPublisher(MemoryPublisher):
    """送信例外を返すPublisher。"""

    def publish(self, frame: PublishedFrame) -> None:
        """送信時に接続例外を発生させる。

        Args:
            frame: 符号化済みフレーム。

        Returns:
            なし。

        Raises:
            ConnectionError: 常に送信を失敗させる。
        """
        raise ConnectionError("送信失敗")


class CountingFailingPublisher(FailingPublisher):
    """送信試行回数を保持し、全送信で失敗する。"""

    def __init__(self) -> None:
        """送信試行カウンターを初期化する。

        Args:
            なし。

        Returns:
            なし。
        """
        self.attempts = 0
        self.attempts_updated = threading.Event()

    def publish(self, frame: PublishedFrame) -> None:
        """送信試行を数えてから接続例外を発生させる。

        Args:
            frame: 符号化済みフレーム。

        Returns:
            なし。

        Raises:
            ConnectionError: 常に送信を失敗させる。
        """
        self.attempts += 1
        self.attempts_updated.set()
        super().publish(frame)


class FailOncePublisher(MemoryPublisher):
    """最初の送信だけ失敗し、次から受理するPublisher。"""

    def __init__(self) -> None:
        """送信試行回数を初期化する。

        Args:
            なし。

        Returns:
            なし。
        """
        super().__init__()
        self.attempts = 0
        self.attempts_updated = threading.Event()

    def publish(self, frame: PublishedFrame) -> None:
        """一度だけ接続例外を返し、以降は送信frameを記録する。

        Args:
            frame: 符号化済みフレーム。

        Returns:
            なし。

        Raises:
            ConnectionError: 最初の送信時。
        """
        self.attempts += 1
        self.attempts_updated.set()
        if self.attempts == 1:
            raise ConnectionError("一時的な送信失敗")
        super().publish(frame)


class FailingClosePublisher(MemoryPublisher):
    """解放時に例外を返すPublisher。"""

    def close(self) -> None:
        """解放失敗を発生させる。

        Args:
            なし。

        Returns:
            なし。

        Raises:
            RuntimeError: 解放が失敗したことを示す。
        """
        raise RuntimeError("解放失敗")


cases = [pytest.param("JPEGとフレーム識別を保持する", id="JPEGとフレーム識別を保持する")]

shutdown_cases = [
    pytest.param(
        "未送信をdropしてtimeout後に再終了する",
        id="未送信をdropしてtimeout後に再終了する",
    )
]


@pytest.mark.parametrize("case", cases)
def test_submit_publishes_jpeg_and_identity(case: str) -> None:
    """JPEG payloadと内部フレーム識別を送信先へ渡す。

    Args:
        case: テストケース名。

    Returns:
        なし。
    """
    publisher = MemoryPublisher()
    frame_publisher = AnnotatedFramePublisher(
        publisher=publisher,
    )
    with frame_publisher:
        assert frame_publisher.submit(
            np.zeros((8, 8, 3), dtype=np.uint8),
            source_time=UnknownSourceTime(kind="unknown"),
        ), case

    frame = publisher.samples[0]
    jpeg_payload = frame.jpeg_payload
    decoded = cv2.imdecode(np.frombuffer(jpeg_payload, dtype=np.uint8), cv2.IMREAD_COLOR)
    assert decoded is not None, case
    assert (frame.frame_seq, frame.source_time) == (
        0,
        UnknownSourceTime(kind="unknown"),
    ), case


@pytest.mark.parametrize(
    "case",
    [pytest.param("submit後の時刻変更を隔離する", id="submit後の時刻変更を隔離する")],
)
def test_submit_copies_mutable_source_time(case: str) -> None:
    """submit後のsource_time変更を送信記録から隔離する。"""
    publisher = MemoryPublisher()
    frame_publisher = AnnotatedFramePublisher(publisher=publisher)
    source_time = {"kind": "capture_utc", "timestamp": "2026-12-09T01:02:03.456Z"}

    with frame_publisher:
        assert frame_publisher.submit(
            np.zeros((8, 8, 3), dtype=np.uint8),
            source_time=source_time,
        ), case
        source_time["timestamp"] = "2026-12-09T01:02:04.456Z"
        assert publisher.samples_updated.wait(timeout=1), case

    assert publisher.samples[0].source_time["timestamp"] == "2026-12-09T01:02:03.456Z", case


@pytest.mark.parametrize(
    "case",
    [
        pytest.param(
            "満杯フレームを破棄して連番を進める",
            id="満杯フレームを破棄して連番を進める",
        ),
    ],
)
def test_full_queue_drops_frames_and_keeps_sequence_gap(case: str) -> None:
    """満杯時に非ブロッキングで破棄し、欠番を残す。

    Args:
        case: テストケース名。

    Returns:
        なし。
    """
    publisher = BlockingPublisher()
    frame_publisher = AnnotatedFramePublisher(
        publisher=publisher,
    )
    source_time = UnknownSourceTime(kind="unknown")
    frame = np.zeros((8, 8, 3), dtype=np.uint8)
    frame_publisher.start()
    assert frame_publisher.submit(frame, source_time=source_time), case
    assert publisher.started.wait(timeout=1), case
    assert frame_publisher.submit(frame, source_time=source_time), case
    assert frame_publisher.submit(frame, source_time=source_time), case
    assert not frame_publisher.submit(frame, source_time=source_time), case
    assert frame_publisher.dropped_frames == 1, case
    # 送信workerがブロック中なのでcloseはqueueをdropしてSTOPを設定しtimeoutする。
    publisher.release.set()
    frame_publisher.close()
    assert not frame_publisher._running, case

    assert frame_publisher.dropped_frames >= 1, case


@pytest.mark.parametrize(
    "case",
    [
        pytest.param(
            "送信失敗後も次のフレームを処理する",
            id="送信失敗後も次のフレームを処理する",
        )
    ],
)
def test_publish_failure_does_not_stop_worker(case: str) -> None:
    """送信障害をワーカー内で隔離して終了処理できる。

    Args:
        case: テストケース名。

    Returns:
        なし。
    """
    publisher = CountingFailingPublisher()
    frame_publisher = AnnotatedFramePublisher(
        publisher=publisher,
    )

    with frame_publisher:
        assert frame_publisher.submit(
            np.zeros((8, 8, 3), dtype=np.uint8),
            source_time=UnknownSourceTime(kind="unknown"),
        ), case
        assert publisher.attempts_updated.wait(timeout=1), case
        time.sleep(PublisherSetting.INITIAL_RETRY_DELAY_SECONDS + 0.05)
        assert frame_publisher.submit(
            np.ones((8, 8, 3), dtype=np.uint8),
            source_time=UnknownSourceTime(kind="unknown"),
        ), case
        assert publisher.attempts_updated.wait(timeout=1), case
    assert publisher.attempts == 2, case
    assert frame_publisher.dropped_frames == 2, case
    assert frame_publisher.publish_failures == 2, case
    assert frame_publisher.successful_send_calls == 0, case


@pytest.mark.parametrize(
    "case",
    [pytest.param("一時送信失敗後に次の新規frameを送る", id="一時送信失敗後に次の新規frameを送る")],
)
def test_send_failure_is_counted_and_later_send_recovers(case: str) -> None:
    """送信失敗frameを再送せず、次のframeで送信を再開する。

    Args:
        case: テストケース名。

    Returns:
        なし。
    """
    publisher = FailOncePublisher()
    frame_publisher = AnnotatedFramePublisher(publisher=publisher)
    frame = np.zeros((8, 8, 3), dtype=np.uint8)

    with frame_publisher:
        assert frame_publisher.submit(
            frame, source_time=UnknownSourceTime(kind="unknown")
        ), case
        assert publisher.attempts_updated.wait(timeout=1), case
        assert frame_publisher.submit(
            frame, source_time=UnknownSourceTime(kind="unknown")
        ), case
        time.sleep(PublisherSetting.INITIAL_RETRY_DELAY_SECONDS + 0.05)
        assert frame_publisher.submit(
            frame, source_time=UnknownSourceTime(kind="unknown")
        ), case
        assert publisher.samples_updated.wait(timeout=1), case

    assert [sample.frame_seq for sample in publisher.samples] == [2], case
    assert frame_publisher.dropped_frames == 2, case
    assert frame_publisher.publish_failures == 1, case
    assert frame_publisher.successful_send_calls == 1, case


@pytest.mark.parametrize(
    "case",
    [pytest.param("Factory初期化失敗後にbackoffして再生成する", id="Factory初期化失敗後にbackoffして再生成する")],
)
def test_publisher_factory_retries_after_backoff(case: str) -> None:
    """初期化失敗をworker内で処理し、backoff後に再生成する。

    Args:
        case: テストケース名。

    Returns:
        なし。
    """
    publisher = MemoryPublisher()
    factory_calls = 0
    first_attempt = threading.Event()

    def create_publisher() -> MemoryPublisher:
        """一度目は失敗し、次の試行でfake publisherを返す。

        Args:
            なし。

        Returns:
            成功時のfake publisher。

        Raises:
            ConnectionError: 初期化の一度目。
        """
        nonlocal factory_calls
        factory_calls += 1
        first_attempt.set()
        if factory_calls == 1:
            raise ConnectionError("session open failed")
        return publisher

    frame_publisher = AnnotatedFramePublisher(publisher_factory=create_publisher)
    frame = np.zeros((8, 8, 3), dtype=np.uint8)

    with frame_publisher:
        assert frame_publisher.submit(
            frame, source_time=UnknownSourceTime(kind="unknown")
        ), case
        assert first_attempt.wait(timeout=1), case
        time.sleep(PublisherSetting.INITIAL_RETRY_DELAY_SECONDS + 0.05)
        assert frame_publisher.submit(
            frame, source_time=UnknownSourceTime(kind="unknown")
        ), case
        assert publisher.samples_updated.wait(timeout=1), case

    assert factory_calls == 2, case
    assert frame_publisher.publisher_init_failures == 1, case
    assert frame_publisher.dropped_frames == 1, case
    assert frame_publisher.successful_send_calls == 1, case


@pytest.mark.parametrize(
    "case",
    [pytest.param("Publisher初期化待ち中もcapture側のframe更新を続ける", id="Publisher初期化待ち中もcapture側のframe更新を続ける")],
)
def test_capture_updates_continue_while_publisher_factory_blocks(case: str) -> None:
    """Publisher初期化待ち中もcapture側のsubmitとstore更新を続ける。

    Args:
        case: テストケース名。

    Returns:
        なし。
    """
    factory_started = threading.Event()
    factory_release = threading.Event()
    publisher = MemoryPublisher()

    def create_publisher() -> MemoryPublisher:
        """workerをeventで待たせてPublisherを返す。

        Args:
            なし。

        Returns:
            初期化完了後のfake publisher。
        """
        factory_started.set()
        factory_release.wait(timeout=2)
        return publisher

    frame_publisher = AnnotatedFramePublisher(publisher_factory=create_publisher)
    frame_store = LatestFrameStore()
    frames = [np.full((8, 8, 3), index, dtype=np.uint8) for index in range(4)]
    frame_publisher.start()
    try:
        assert frame_publisher.submit(
            frames[0], source_time=UnknownSourceTime(kind="unknown")
        ), case
        assert factory_started.wait(timeout=1), case

        accepted_frames = [
            frame_publisher.submit(
                frame, source_time=UnknownSourceTime(kind="unknown")
            )
            for frame in frames[1:]
        ]
        for frame in frames[1:]:
            frame_store.update(frame)
        assert accepted_frames == [True, True, False], case
        np.testing.assert_array_equal(frame_store.get_latest(), frames[-1])
    finally:
        factory_release.set()
        frame_publisher.close()

    assert frame_publisher.dropped_frames == 2, case


@pytest.mark.parametrize(
    "case",
    [pytest.param("workerのJPEG符号化失敗をcapture callerへ返さない", id="workerのJPEG符号化失敗をcapture callerへ返さない")],
)
def test_encoding_failure_stays_inside_worker(
    case: str,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """JPEG符号化例外を隔離し、queue dropとして数える。

    Args:
        case: テストケース名。
        monkeypatch: cv2.imencodeを差し替えるfixture。

    Returns:
        なし。
    """
    publisher = MemoryPublisher()

    def fail_encode(*args: object, **kwargs: object) -> tuple[bool, object]:
        """encoder失敗を再現する。

        Args:
            args: OpenCV encoder引数。
            kwargs: OpenCV encoder keyword引数。

        Returns:
            使用されない。

        Raises:
            cv2.error: encoder異常。
        """
        raise cv2.error("encoder failure")

    monkeypatch.setattr("io_env.annotated_publisher.cv2.imencode", fail_encode)
    frame_publisher = AnnotatedFramePublisher(publisher=publisher)
    with frame_publisher:
        assert frame_publisher.submit(
            np.zeros((8, 8, 3), dtype=np.uint8),
            source_time=UnknownSourceTime(kind="unknown"),
        ), case

    assert frame_publisher.encoding_failures == 1, case
    assert frame_publisher.dropped_frames == 1, case
    assert publisher.samples == [], case


@pytest.mark.parametrize(
    "case",
    [pytest.param("Publisher close失敗をworker内で記録する", id="Publisher close失敗をworker内で記録する")],
)
def test_factory_publisher_close_failure_is_observable(case: str) -> None:
    """Publisher close例外を呼び出し側へ伝播させず数える。

    Args:
        case: テストケース名。

    Returns:
        なし。
    """
    publisher = FailingClosePublisher()
    frame_publisher = AnnotatedFramePublisher(publisher_factory=lambda: publisher)
    with frame_publisher:
        assert frame_publisher.submit(
            np.zeros((8, 8, 3), dtype=np.uint8),
            source_time=UnknownSourceTime(kind="unknown"),
        ), case
        assert publisher.samples_updated.wait(timeout=1), case

    assert frame_publisher.publisher_close_failures == 1, case
    assert frame_publisher.successful_send_calls == 1, case


@pytest.mark.parametrize("case", shutdown_cases)
def test_close_drops_pending_and_can_retry_after_timeout(case: str) -> None:
    """未送信をdropし、timeout後にworkerを再終了できる。

    Args:
        case: テストケース名。

    Returns:
        なし。
    """
    publisher = BlockingPublisher()
    frame_publisher = AnnotatedFramePublisher(
        publisher=publisher,
        queue_capacity=PublisherSetting.MINIMUM_QUEUE_CAPACITY,
    )
    frame = np.zeros((8, 8, 3), dtype=np.uint8)
    frame_publisher.start()
    assert frame_publisher.submit(
        frame, source_time=UnknownSourceTime(kind="unknown")
    ), case
    assert publisher.started.wait(timeout=1), case
    assert frame_publisher.submit(
        frame, source_time=UnknownSourceTime(kind="unknown")
    ), case

    with pytest.raises(TimeoutError, match="Publisher worker"):
        frame_publisher.close()
    assert frame_publisher.dropped_frames == 1, case

    publisher.release.set()
    frame_publisher.close()
    assert [record.frame_seq for record in publisher.samples] == [0], case
