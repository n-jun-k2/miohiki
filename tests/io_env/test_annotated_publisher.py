"""IO_ENVの非同期フレームPublisherのテスト。"""

from __future__ import annotations

import threading

import cv2
import numpy as np
import pytest

from io_env.annotated_publisher import (
    AnnotatedFramePublisher,
    PublishedFrame,
    PublisherSetting,
    UnknownSourceTime,
)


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
        assert frame_publisher.submit(
            np.ones((8, 8, 3), dtype=np.uint8),
            source_time=UnknownSourceTime(kind="unknown"),
        ), case
        assert publisher.attempts_updated.wait(timeout=1), case
    assert publisher.attempts == 2, case
    assert frame_publisher.dropped_frames == 2, case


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
