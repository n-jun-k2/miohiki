"""IO_ENVの最新フレーム保持と読み書きの独立性を検証する。"""

from __future__ import annotations

from threading import Event, Thread

import pytest

from io_env.frame_store import FrameLike, LatestFrameStore


class BlockingFrame:
    """copy処理をテスト内で同期できるフレーム。"""

    def __init__(self, value: bytes, copy_started: Event, allow_copy: Event) -> None:
        """コピー前後を同期するフレームを初期化する。

        Args:
            value: コピーされるフレーム内容。
            copy_started: copy開始時に通知するEvent。
            allow_copy: コピー完了を許可するEvent。

        Returns:
            なし。
        """
        self.value = value
        self.copy_started = copy_started
        self.allow_copy = allow_copy

    def copy(self) -> bytearray:
        """更新スレッドのコピー処理を同期して独立データを返す。

        Args:
            なし。

        Returns:
            フレーム内容を持つ独立したbytearray。
        """
        self.copy_started.set()
        self.allow_copy.wait()
        return bytearray(self.value)


def _update_frame(store: LatestFrameStore, frame: BlockingFrame) -> None:
    """別スレッドから最新フレームを更新する。

    Args:
        store: 更新対象のフレームストア。
        frame: 更新に使う同期可能なフレーム。

    Returns:
        なし。
    """
    store.update(frame)


def _read_latest_frame(
    store: LatestFrameStore,
    read_completed: Event,
    results: list[FrameLike | None],
) -> None:
    """別スレッドからフレーム取得を開始して結果を記録する。

    Args:
        store: 読み取り対象のフレームストア。
        read_completed: 読み取り完了時に通知するEvent。
        results: 取得したフレームを記録する一覧。

    Returns:
        なし。
    """
    try:
        results.append(store.get_latest())
    finally:
        read_completed.set()


frame_cases = [
    ("初期状態：最新フレームなし", [], None),
    ("更新：最新フレームを取得", [bytearray(b"first")], bytearray(b"first")),
    (
        "更新：最後のフレームを保持",
        [bytearray(b"first"), bytearray(b"latest")],
        bytearray(b"latest"),
    ),
]


@pytest.mark.parametrize("case,frames,expected", frame_cases, ids=[case[0] for case in frame_cases])
def test_get_latest_returns_latest_frame(
    case: str,
    frames: list[bytearray],
    expected: bytearray | None,
) -> None:
    """未公開状態と更新後の最新フレームを取得できることを確認する。

    Args:
        case: テストケース名。
        frames: 順に登録するフレーム。
        expected: 期待する最新フレーム。

    Returns:
        なし。
    """
    store = LatestFrameStore()

    for frame in frames:
        store.update(frame)

    actual = store.get_latest()

    assert actual == expected, case


def test_get_latest_can_be_repeated_without_consuming_frame() -> None:
    """取得を繰り返しても保持中のフレームが消費されないことを確認する。

    Args:
        なし。

    Returns:
        なし。
    """
    store = LatestFrameStore()
    store.update(bytearray(b"latest"))

    first_read = store.get_latest()
    second_read = store.get_latest()

    assert first_read == bytearray(b"latest")
    assert second_read == bytearray(b"latest")
    assert first_read is not second_read


def test_update_and_get_return_independent_copies() -> None:
    """入力フレームと取得フレームの変更が保持データに影響しないことを確認する。

    Args:
        なし。

    Returns:
        なし。
    """
    store = LatestFrameStore()
    source_frame = bytearray(b"frame")
    store.update(source_frame)
    source_frame[0] = ord("X")

    retrieved_frame = store.get_latest()
    assert retrieved_frame == bytearray(b"frame")
    assert retrieved_frame is not None
    retrieved_frame[0] = ord("Y")

    assert store.get_latest() == bytearray(b"frame")


def test_new_update_does_not_mutate_a_previously_retrieved_frame() -> None:
    """新しいフレームの登録で取得済みフレームが変更されないことを確認する。

    Args:
        なし。

    Returns:
        なし。
    """
    store = LatestFrameStore()
    store.update(bytearray(b"first"))
    previous_frame = store.get_latest()

    store.update(bytearray(b"next"))

    assert previous_frame == bytearray(b"first")
    assert store.get_latest() == bytearray(b"next")


def test_concurrent_updates_and_reads_return_complete_frames() -> None:
    """更新と取得が競合しても読み手が混在したフレームを受け取らないことを確認する。

    Args:
        なし。

    Returns:
        なし。
    """
    store = LatestFrameStore()
    store.update(bytearray(b"previous"))
    copy_started = Event()
    allow_copy = Event()
    read_completed = Event()
    frame = BlockingFrame(b"complete-frame", copy_started, allow_copy)
    writer = Thread(target=_update_frame, args=(store, frame))
    reader: Thread | None = None
    results: list[FrameLike | None] = []
    writer.start()

    try:
        assert copy_started.wait(timeout=2)
        reader = Thread(target=_read_latest_frame, args=(store, read_completed, results))
        reader.start()
        assert read_completed.wait(timeout=2)
    finally:
        allow_copy.set()
        writer.join(timeout=2)
        if reader is not None:
            reader.join(timeout=2)

    assert not writer.is_alive()
    assert reader is not None and not reader.is_alive()
    assert results[0] in (bytearray(b"previous"), bytearray(b"complete-frame"))
    assert store.get_latest() == bytearray(b"complete-frame")
