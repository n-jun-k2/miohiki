"""LightFC の追跡結果を Zenoh SHM バッファから配信する。"""

import json
from enum import IntEnum, StrEnum
from typing import Protocol

import zenoh

from common.zenoh_enums import AnnotatedFrameKey


class ResultSetting(IntEnum):
    """SHM プールのサイズ。"""

    SHM_POOL_BYTES = 1024 * 1024


class ResultFormat(StrEnum):
    """追跡結果の Zenoh キーと encoding。"""

    PREFIX = "miohiki/track-env/results/v1/lightfc"
    JSON = "application/json"


class Session(Protocol):
    """結果の Zenoh 配信に必要な操作。"""

    def put(self, key: str, payload: object, *, encoding: str) -> None:
        """結果を指定キーへ配信する。

        Args:
            key: 追跡結果キー。
            payload: Zenoh SHM のバッファ。
            encoding: payload の形式。
        Returns:
            なし。
        """
        ...


class ResultPublisher:
    """追跡結果を書き込む SHM プールと Zenoh セッション。"""

    def __init__(self, session: Session) -> None:
        """指定セッションを使う SHM プールを作る。

        Args:
            session: Zenoh セッション。
        Returns:
            なし。
        """
        self._session = session
        self._provider = zenoh.shm.ShmProvider.default_backend(ResultSetting.SHM_POOL_BYTES)

    def publish(self, result: dict) -> None:
        """元フレーム識別子を含む結果を SHM に書いて配信する。

        Args:
            result: 入力フレームの key・frame_seq・event と追跡 bbox。
        Returns:
            なし。
        Raises:
            ValueError: フレームキーや数値が不正な場合。
            Exception: SHM 確保または送信が失敗した場合。
        """
        key = result["key"]
        parts = key.split("/")
        if len(parts) != 7 or "/".join(parts[:4]) != AnnotatedFrameKey.PREFIX:
            raise ValueError("結果に対応するフレームキーが不正です")
        result_key = f"{ResultFormat.PREFIX}/{'/'.join(parts[4:])}"
        payload = json.dumps(result, allow_nan=False, separators=(",", ":")).encode("utf-8")
        buffer = self._provider.alloc(len(payload), policy=zenoh.shm.GarbageCollect())
        buffer[:] = payload
        self._session.put(result_key, buffer, encoding=ResultFormat.JSON)
