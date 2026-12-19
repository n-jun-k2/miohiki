"""LightFC の追跡結果を Zenoh SHM バッファから配信する。"""

import json
import math
import threading
from dataclasses import dataclass
from enum import IntEnum, StrEnum
from typing import Protocol

import zenoh

from common.zenoh_enums import AnnotatedFrameKey, ZenohSetting


class ResultSetting(IntEnum):
    """SHM プールと結果購読キューの設定。"""

    SHM_POOL_BYTES = 1024 * 1024
    SUBSCRIBER_QUEUE_CAPACITY = 1


class ResultFormat(StrEnum):
    """追跡結果の Zenoh キーと encoding。"""

    PREFIX = "miohiki/track-env/results/v1/lightfc"
    JSON = "application/json"


@dataclass(frozen=True)
class TrackingResult:
    """一つの入力フレームに対応する追跡結果。"""

    frame_key: str
    frame_seq: int
    bbox: tuple[float, float, float, float]


def decode_result(result_key: str, payload: bytes, frame_key: str, frame_prefix: str = AnnotatedFrameKey.PREFIX) -> TrackingResult:
    """追跡結果と入力ストリームの対応・数値を検証する。

    Args:
        result_key: 追跡結果の Zenoh キー。
        payload: JSON 形式の追跡結果。
        frame_key: 現在の入力ストリームキー。
        frame_prefix: 許可するフレームキーの接頭辞。
    Returns:
        検証済みのフレーム番号と BBOX。
    Raises:
        ValueError: 入力が不正または別ストリームの場合。
    """
    parts = frame_key.split("/")
    if len(parts) < 4 or "/".join(parts[:-3]) != frame_prefix:
        raise ValueError("入力フレームキーが不正です")
    if result_key != f"{ResultFormat.PREFIX}/{'/'.join(parts[-3:])}":
        raise ValueError("追跡結果のキーが一致しません")
    try:
        result = json.loads(payload)
    except (ValueError, UnicodeDecodeError) as error:
        raise ValueError("追跡結果が JSON ではありません") from error
    if not isinstance(result, dict) or result.get("key") != frame_key:
        raise ValueError("追跡結果の元フレームキーが一致しません")
    seq = result.get("frame_seq")
    if type(seq) is not int or not 0 <= seq <= ZenohSetting.UINT64_MAX:
        raise ValueError("追跡結果のフレーム番号が不正です")
    bbox = result.get("bbox")
    if not isinstance(bbox, list) or len(bbox) != 4:
        raise ValueError("追跡結果の BBOX が不正です")
    try:
        valid_numbers = all(type(value) in (int, float) and math.isfinite(value) for value in bbox)
    except OverflowError:
        valid_numbers = False
    if not valid_numbers:
        raise ValueError("追跡結果の BBOX は有限の数値で指定してください")
    x, y, width, height = bbox
    if x < 0 or y < 0 or width <= 0 or height <= 0:
        raise ValueError("追跡結果の BBOX が不正です")
    if result.get("event") not in ("initialized", "tracked"):
        raise ValueError("追跡結果の event が不正です")
    return TrackingResult(frame_key, seq, (x, y, width, height))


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

    def __init__(self, session: Session, frame_prefix: str = AnnotatedFrameKey.PREFIX) -> None:
        """指定セッションを使う SHM プールを作る。

        Args:
            session: Zenoh セッション。
            frame_prefix: 許可するフレームキーの接頭辞。
        Returns:
            なし。
        """
        self._session = session
        self._frame_prefix = frame_prefix
        self._provider = zenoh.shm.ShmProvider.default_backend(ResultSetting.SHM_POOL_BYTES)
        self._lock = threading.Lock()
        self._latest: tuple[str, zenoh.shm.ZShmMut] | None = None

    def clear(self) -> None:
        """保持中の追跡結果を空にする。

        Args:
            なし。
        Returns:
            なし。
        """
        with self._lock:
            self._latest = None

    def reply(self, query: zenoh.Query) -> None:
        """結果が存在する場合に問い合わせへ SHM で応答する。

        Args:
            query: 現在の追跡結果を要求する Zenoh query。
        Returns:
            なし。
        """
        with self._lock:
            if self._latest is None or str(query.key_expr) != self._latest[0]:
                return
            key, stored = self._latest
            payload = bytes(stored)
        buffer = self._provider.alloc(len(payload), policy=zenoh.shm.GarbageCollect())
        buffer[:] = payload
        query.reply(key, buffer, encoding=ResultFormat.JSON)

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
        if len(parts) < 4 or "/".join(parts[:-3]) != self._frame_prefix:
            raise ValueError("結果に対応するフレームキーが不正です")
        result_key = f"{ResultFormat.PREFIX}/{'/'.join(parts[-3:])}"
        payload = json.dumps(result, allow_nan=False, separators=(",", ":")).encode("utf-8")
        stored = self._provider.alloc(len(payload), policy=zenoh.shm.GarbageCollect())
        stored[:] = payload
        outgoing = self._provider.alloc(len(payload), policy=zenoh.shm.GarbageCollect())
        outgoing[:] = payload
        self._session.put(result_key, outgoing, encoding=ResultFormat.JSON)
        with self._lock:
            self._latest = (result_key, stored)
