"""IO_ENVの最新フレームをプロセス内で安全に共有する。"""

from __future__ import annotations

from threading import Lock
from typing import Protocol


class FrameLike(Protocol):
    """独立した画像コピーを作れるフレームの最小インターフェース。"""

    def copy(self) -> FrameLike:
        """フレームの独立したコピーを返す。

        Args:
            なし。

        Returns:
            元データと独立したフレーム。
        """
        ...


class LatestFrameStore:
    """最新フレーム1枚を保持し、読み手へ独立したコピーを返す。"""

    def __init__(self) -> None:
        """空のフレームストアを初期化する。

        Args:
            なし。

        Returns:
            なし。
        """
        self._lock = Lock()
        self._latest_frame: FrameLike | None = None

    def update(self, frame: FrameLike) -> None:
        """最新フレームを更新する。

        Args:
            frame: 保存するフレーム。ストア内では独立したコピーを保持する。

        Returns:
            なし。
        """
        frame_snapshot = frame.copy()
        with self._lock:
            self._latest_frame = frame_snapshot

    def get_latest(self) -> FrameLike | None:
        """最新フレームの独立したコピーを返す。

        Args:
            なし。

        Returns:
            最新フレームのコピー。まだ更新されていない場合はNone。
        """
        with self._lock:
            frame_snapshot = self._latest_frame

        if frame_snapshot is None:
            return None

        return frame_snapshot.copy()
