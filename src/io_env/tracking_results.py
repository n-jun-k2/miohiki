"""Zenoh の問い合わせで追跡結果の現在値を非同期に読み取る。"""

import logging
import threading
from collections.abc import Callable, Iterable
from enum import IntEnum

import zenoh

from common.zenoh_results import ResultFormat, TrackingResult, decode_result

LOGGER = logging.getLogger(__name__)


class PollSetting(IntEnum):
    """問い合わせ間隔とタイムアウト。"""

    INTERVAL_MILLISECONDS = 100
    TIMEOUT_MILLISECONDS = 300
    MILLISECONDS_PER_SECOND = 1000


class TrackingResultReader:
    """フレーム処理を待たせず、結果の現在値を周期的に問い合わせる。"""

    def __init__(self, frame_key: str, query: Callable[[str, float], Iterable[zenoh.Reply]]) -> None:
        """対象のフレームと問い合わせ関数を保持する。

        Args:
            frame_key: 対象のフレームキー。
            query: キーとタイムアウトを受け取り応答を返す関数。
        Returns:
            なし。
        """
        self.frame_key = frame_key
        self.query = query
        self.result_key = f"{ResultFormat.PREFIX}/{'/'.join(frame_key.split('/')[-3:])}"
        self._latest: TrackingResult | None = None
        self._lock = threading.Lock()
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._run, name="tracking-result-reader", daemon=True)

    def start(self) -> None:
        """問い合わせ worker を開始する。

        Args:
            なし。
        Returns:
            なし。
        """
        self._thread.start()

    def close(self) -> None:
        """問い合わせ worker の終了を待つ。

        Args:
            なし。
        Returns:
            なし。
        """
        self._stop.set()
        self._thread.join()

    def latest(self) -> TrackingResult | None:
        """最後の問い合わせで取得した現在値を返す。

        Args:
            なし。
        Returns:
            追跡結果。出力が空または取得できない場合は None。
        """
        with self._lock:
            return self._latest

    def poll(self) -> None:
        """現在値を取得し、応答がなければ保持結果を空にする。

        Args:
            なし。
        Returns:
            なし。
        """
        latest = None
        try:
            timeout = PollSetting.TIMEOUT_MILLISECONDS / PollSetting.MILLISECONDS_PER_SECOND
            for reply in self.query(self.result_key, timeout):
                sample = reply.ok
                if sample is None:
                    continue
                result = decode_result(str(sample.key_expr), sample.payload.to_bytes(), self.frame_key, self.frame_key.rsplit('/', 3)[0])
                if latest is None or result.frame_seq > latest.frame_seq:
                    latest = result
        except Exception:
            LOGGER.exception("追跡結果を取得できません")
            latest = None
        with self._lock:
            self._latest = latest

    def _run(self) -> None:
        """終了まで一定間隔で現在値を問い合わせる。

        Args:
            なし。
        Returns:
            なし。
        """
        interval = PollSetting.INTERVAL_MILLISECONDS / PollSetting.MILLISECONDS_PER_SECOND
        while not self._stop.is_set():
            self.poll()
            self._stop.wait(interval)
