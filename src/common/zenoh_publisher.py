"""JPEG フレームとメタデータを同一の Zenoh Sample として配信する。

キー、時刻、処理経路の形式は Issue #18 および #45 の通信契約に従う。
"""

from __future__ import annotations

import json
import logging
import re
import uuid
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import NotRequired, Protocol, TypedDict

import zenoh

from common.frame import PublishedFrame, SourceTime
from common.zenoh_config import make_config
from common.bbox import validate_bbox_for_frame
from common.zenoh_enums import (
    AnnotatedFrameKey,
    FrameEncoding,
    FrameIdentity,
    InitialBboxKey,
    OverlayProfile,
    PathAction,
    PathService,
    TimestampFormat,
    ZenohSetting,
)


LOGGER = logging.getLogger(__name__)


class PathEvent(TypedDict):
    """Issue #45で定義する3-fieldの処理経路event。"""

    service: str
    action: str
    at: str


class FrameMetadata(TypedDict):
    """Issue #18のJPEG Sampleに添付するJSON metadata。"""

    schema_version: int
    io_env_id: str
    camera_id: str
    publisher_session_id: str
    frame_seq: int
    source_time: SourceTime
    overlay_profile: str
    width_px: int
    height_px: int
    path: list[PathEvent]
    initial_bbox: NotRequired[InitialBoundingBoxMetadata]


class InitialBoundingBoxMetadata(TypedDict):
    """Frameに対応する固定初期BBOXのpixel値。"""

    x_px: int
    y_px: int
    width_px: int
    height_px: int


class PublisherEntity(Protocol):
    """Zenoh Publisherの利用する最小操作。"""

    def put(self, payload: bytes, *, encoding: str, attachment: bytes) -> None:
        """画像payloadとJSON attachmentを一つのSampleで送る。

        Args:
            payload: JPEG byte列。
            encoding: Zenoh encoding名。
            attachment: UTF-8 metadata byte列。

        Returns:
            なし。
        """
        ...

    def undeclare(self) -> None:
        """Publisherを明示的に解放する。

        Args:
            なし。

        Returns:
            なし。
        """
        ...


class ZenohSession(Protocol):
    """Zenoh Sessionの利用する最小操作。"""

    def put(self, key_expr: str, payload: bytes) -> object:
        """指定キーへデータを配信する。

        Args:
            key_expr: 配信先。
            payload: 配信するバイト列。
        Returns:
            Zenoh の送信結果。
        """
        ...

    def get(self, key_expr: str, *, timeout: float) -> Iterable[zenoh.Reply]:
        """指定キーの現在値を問い合わせる。

        Args:
            key_expr: 問い合わせ先。
            timeout: 応答を待つ最大秒数。
        Returns:
            応答を反復できるハンドラー。
        """
        ...

    def declare_publisher(self, key_expr: str, *, encoding: str) -> PublisherEntity:
        """keyへPublisherを一度だけ宣言する。

        Args:
            key_expr: publisher key expression。
            encoding: Sample payload encoding。

        Returns:
            宣言したPublisher entity。
        """
        ...

    def close(self) -> None:
        """Sessionとそのentityを解放する。

        Args:
            なし。

        Returns:
            なし。
        """
        ...

    def declare_subscriber(self, key_expr: str, handler: object = None) -> object:
        """指定キーの購読を開始する。

        Args:
            key_expr: 購読するキー式。
            handler: 受信キューの設定。
        Returns:
            宣言した購読者。
        """
        ...


@dataclass(frozen=True)
class FramePublisherSettings:
    """配信元の識別子、接続先、および画像の描画状態。

    io_env_id と camera_id はキーの一部となる。接続先と待受先は
    空文字ならそれぞれ明示設定しない。overlay_profile は画像内の描画状態を示す。
    """

    io_env_id: str
    camera_id: str
    connect_endpoint: str = ""
    listen_endpoint: str = ""
    overlay_profile: OverlayProfile = OverlayProfile.BBOX_AND_TRACK_ID
    initial_bbox_key: str = InitialBboxKey.PREFIX
    frame_key: str = AnnotatedFrameKey.PREFIX


def is_valid_identifier(identifier: str) -> bool:
    """keyに使えるASCII IDか判定する。

    Args:
        identifier: 検証する論理ID。

    Returns:
        1〜64文字の ASCII 英数字、アンダースコア、ハイフンのみなら True。
    """
    if not isinstance(identifier, str):
        return False
    if not 1 <= len(identifier) <= ZenohSetting.MAXIMUM_IDENTIFIER_CHARACTERS:
        return False
    return identifier.isascii() and all(
        character.isalnum() or character in "_-" for character in identifier
    )


def build_frame_key(settings: FramePublisherSettings, session_id: str) -> str:
    """stream identityから固定Zenoh keyを作る。

    Args:
        settings: Publisherとcameraの安定ID。
        session_id: この Publisher インスタンスを識別する UUIDv4。

    Returns:
        Issue #18で定義するannotated frame key。

    Raises:
        ValueError: IDまたはsession UUIDが不正な場合。
    """
    if not is_valid_identifier(settings.io_env_id):
        raise ValueError("io_env_idは1〜64文字のASCII key IDで指定してください")
    if not is_valid_identifier(settings.camera_id):
        raise ValueError("camera_idは1〜64文字のASCII key IDで指定してください")
    if not is_uuid_v4(session_id):
        raise ValueError("publisher_session_idはUUIDv4で指定してください")

    return (
        f"{settings.frame_key}/{settings.io_env_id}/"
        f"{settings.camera_id}/{session_id}"
    )


def is_uuid_v4(value: str) -> bool:
    """文字列がUUID version 4か判定する。

    Args:
        value: 検証対象文字列。

    Returns:
        UUIDv4形式ならTrue。
    """
    if not isinstance(value, str):
        return False
    try:
        return uuid.UUID(value).version == 4
    except (ValueError, AttributeError):
        return False


def make_zenoh_config(settings: FramePublisherSettings) -> zenoh.Config:
    """探索を無効にし、共有メモリを有効にした peer 設定を作る。

    Args:
        settings: 明示的な待受先と接続先。空文字の項目は設定しない。

    Returns:
        セッション開始時に使用する Zenoh 設定。

    Notes:
        マルチキャストと gossip の探索を無効にする。共有メモリと転送最適化の
        設定を有効にするが、この設定だけでは実際に共有メモリが使われたことを
        確認できない。利用には Zenoh と実行環境の対応も必要。
    """
    return make_config(
        connect_endpoint=settings.connect_endpoint,
        listen_endpoint=settings.listen_endpoint,
    )


def build_path_event(timestamp: datetime) -> PathEvent:
    """IO_ENV の送信経路イベントを UTC のミリ秒精度で作る。

    Args:
        timestamp: タイムゾーン付きのイベント時刻。UTC に変換する。

    Returns:
        `{service, action, at}` のpath event。

    Raises:
        ValueError: timestampがtimezone-awareでない場合。
    """
    if timestamp.tzinfo is None or timestamp.utcoffset() is None:
        raise ValueError("path event時刻にはtimezoneを指定してください")
    utc_timestamp = timestamp.astimezone(timezone.utc)
    return {
        "service": PathService.IO_ENV,
        "action": PathAction.PUBLISH,
        "at": utc_timestamp.isoformat(timespec="milliseconds").replace(
            "+00:00", "Z"
        ),
    }


def build_metadata_attachment(
    frame: PublishedFrame,
    *,
    settings: FramePublisherSettings,
    session_id: str,
    timestamp: datetime | Callable[[], datetime],
) -> bytes:
    """JPEG フレームに添付する UTF-8 JSON メタデータを作る。

    Args:
        frame: JPEG、連番、入力元時刻、画像寸法、任意の初期 BBOX。
        settings: 配信元 ID と描画状態を含む設定。
        session_id: Publisher インスタンスの UUIDv4。
        timestamp: タイムゾーン付き時刻、または経路イベント作成時に呼ぶ関数。

    Returns:
        同一 Sample の attachment に格納する UTF-8 JSON バイト列。

    Raises:
        ValueError: 識別子、フレーム情報、BBOX、時刻、または path 上限が不正な場合。

    Notes:
        path は IO_ENV の publish イベントを一つ含む。イベント時刻を取得した後に
        JSON を生成するため、時刻は put の開始時刻そのものではない。
    """
    build_frame_key(settings, session_id)
    if type(frame.frame_seq) is not int or not 0 <= frame.frame_seq <= ZenohSetting.UINT64_MAX:
        raise ValueError("frame_seqはuint64の整数で指定してください")
    if type(frame.width_px) is not int or frame.width_px <= 0:
        raise ValueError("width_pxは正の整数で指定してください")
    if type(frame.height_px) is not int or frame.height_px <= 0:
        raise ValueError("height_pxは正の整数で指定してください")
    validate_source_time(frame.source_time)

    path_event_count = ZenohSetting.INITIAL_PATH_EVENT_COUNT
    if path_event_count > ZenohSetting.MAXIMUM_PATH_EVENTS:
        raise ValueError("pathイベント数が上限を超えました")
    metadata: FrameMetadata = {
        "schema_version": ZenohSetting.SCHEMA_VERSION,
        "io_env_id": settings.io_env_id,
        "camera_id": settings.camera_id,
        "publisher_session_id": session_id,
        "frame_seq": frame.frame_seq,
        "source_time": frame.source_time,
        "overlay_profile": settings.overlay_profile,
        "width_px": frame.width_px,
        "height_px": frame.height_px,
        "path": [],
    }
    if frame.initial_bbox is not None:
        validate_bbox_for_frame(frame.initial_bbox, frame.width_px, frame.height_px)
        x_px, y_px, width_px, height_px = frame.initial_bbox
        metadata["initial_bbox"] = {
            "x_px": x_px,
            "y_px": y_px,
            "width_px": width_px,
            "height_px": height_px,
        }
    event_timestamp = timestamp() if callable(timestamp) else timestamp
    path = [build_path_event(event_timestamp)]
    encoded_path = json.dumps(path, separators=(",", ":")).encode("utf-8")
    if len(encoded_path) > ZenohSetting.MAXIMUM_PATH_BYTES:
        raise ValueError("path JSONが5 KiB上限を超えました")
    metadata["path"] = path
    return json.dumps(metadata, ensure_ascii=False, separators=(",", ":")).encode(
        "utf-8"
    )


def validate_source_time(source_time: SourceTime) -> None:
    """入力元時刻が種別ごとの通信契約に合うことを検証する。

    Args:
        source_time: 種別と時刻情報を持つメタデータ。

    Returns:
        なし。

    Raises:
        ValueError: 種別、フィールド、型、値、または時計同期情報が不正な場合。
    """
    if not isinstance(source_time, dict):
        raise ValueError("source_timeはobjectで指定してください")

    kind = source_time.get("kind")
    optional_fields_valid = validate_clock_sync(source_time)
    if kind == "unknown":
        valid = set(source_time) == {"kind"}
    elif kind == "capture_utc":
        timestamp = source_time.get("timestamp")
        valid = (
            set(source_time) - {"clock_sync"} == {"kind", "timestamp"}
            and optional_fields_valid
            and isinstance(timestamp, str)
            and timestamp.endswith(TimestampFormat.UTC_SUFFIX)
            and is_rfc3339_utc_timestamp(timestamp)
        )
    elif kind == "media_pts":
        time_base = source_time.get("time_base")
        valid = (
            set(source_time) - {"clock_sync"}
            == {"kind", "ticks", "time_base", "provenance"}
            and optional_fields_valid
            and type(source_time.get("ticks")) is int
            and isinstance(time_base, dict)
            and type(time_base.get("num")) is int
            and type(time_base.get("den")) is int
            and time_base["num"] > 0
            and time_base["den"] > 0
            and source_time.get("provenance") in ("measured", "derived")
        )
    elif kind == "device_clock":
        time_base = source_time.get("time_base")
        valid = (
            set(source_time) - {"clock_sync"}
            == {"kind", "ticks", "clock_id", "time_base"}
            and optional_fields_valid
            and type(source_time.get("ticks")) is int
            and is_valid_identifier(source_time.get("clock_id", ""))
            and isinstance(time_base, dict)
            and type(time_base.get("num")) is int
            and type(time_base.get("den")) is int
            and time_base["num"] > 0
            and time_base["den"] > 0
        )
    else:
        valid = False

    if not valid:
        raise ValueError("source_timeがIssue #18のtagged schemaに適合しません")


def is_rfc3339_utc_timestamp(timestamp: str) -> bool:
    """末尾が Z の UTC RFC3339 形式で、有効な日時か判定する。

    Args:
        timestamp: 判定する文字列。

    Returns:
        RFC3339 UTC timestampならTrue。
    """
    try:
        if re.fullmatch(TimestampFormat.RFC3339_UTC_PATTERN, timestamp) is None:
            return False
        parsed = datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
    except ValueError:
        return False
    return (
        parsed.tzinfo is not None
        and parsed.utcoffset() == timezone.utc.utcoffset(parsed)
    )


def validate_clock_sync(source_time: SourceTime) -> bool:
    """任意clock_syncが契約上の型・値か判定する。

    Args:
        source_time: clock_syncを含む可能性のあるsource時刻。

    Returns:
        省略、またはstateと非負uncertaintyが妥当ならTrue。
    """
    if "clock_sync" not in source_time:
        return True
    clock_sync = source_time["clock_sync"]
    return (
        isinstance(clock_sync, dict)
        and set(clock_sync) == {"state", "uncertainty_ns"}
        and clock_sync.get("state") in ("synced", "unsynced", "unknown")
        and type(clock_sync.get("uncertainty_ns")) is int
        and clock_sync["uncertainty_ns"] >= 0
    )


class ZenohFramePublisher:
    """一つの Zenoh セッションと固定キーの Publisher を再利用する送信先。"""

    def __init__(
        self,
        settings: FramePublisherSettings,
        *,
        clock: Callable[[], datetime] | None = None,
        session_id_factory: Callable[[], str] | None = None,
    ) -> None:
        """Sessionとstream Publisherを一度開く。

        Args:
            settings: IO_ENV identityとZenoh endpoint設定。
            clock: 送信経路イベント用のタイムゾーン付き時刻を返す関数。
                省略時は現在の UTC 時刻を使用する。
            session_id_factory: Publisher の UUIDv4 を生成する関数。
                省略時は新しい UUIDv4 を生成する。

        Returns:
            なし。

        Raises:
            ValueError: ID または生成された UUID が不正な場合。
            Exception: セッションの開始または Publisher の宣言に失敗した場合。

        Notes:
            Publisher の宣言に失敗した場合、開いたセッションの解放を試みる。
        """
        self._settings = settings
        self._clock = clock or (lambda: datetime.now(timezone.utc))
        make_session_id = session_id_factory or (lambda: str(uuid.uuid4()))
        self._session_id = make_session_id()
        self._key = build_frame_key(settings, self._session_id)
        self._session: ZenohSession = zenoh.open(make_zenoh_config(settings))
        try:
            self._publisher = self._session.declare_publisher(
                self._key, encoding=FrameEncoding.JPEG
            )
        except Exception:
            try:
                self._session.close()
            except Exception:
                LOGGER.exception(
                    "Publisher宣言に失敗した後のZenoh Session解放にも失敗しました"
                )
            raise
        self._closed = False

    @property
    def key(self) -> str:
        """このPublisherが宣言したstream keyを返す。

        Args:
            なし。

        Returns:
            key expression。
        """
        return self._key

    def declare_result_subscriber(self) -> object:
        """フレーム配信と同じセッションで追跡結果を購読する。

        Args:
            なし。
        Returns:
            追跡結果の購読者。
        """
        from common.zenoh_results import ResultFormat, ResultSetting

        result_key = f"{ResultFormat.PREFIX}/{'/'.join(self._key.split('/')[-3:])}"
        return self._session.declare_subscriber(
            result_key, zenoh.handlers.RingChannel(ResultSetting.SUBSCRIBER_QUEUE_CAPACITY)
        )

    def query_results(self, key: str, timeout: float) -> Iterable[zenoh.Reply]:
        """同じセッションで追跡結果の現在値を問い合わせる。

        Args:
            key: 結果を読み取る Zenoh キー。
            timeout: 応答を待つ最大秒数。
        Returns:
            Zenoh の応答を受け取るハンドラー。
        """
        return self._session.get(key, timeout=timeout)

    @property
    def session_id(self) -> str:
        """この Publisher インスタンスの UUIDv4 を返す。

        Args:
            なし。

        Returns:
            publisher_session_id。
        """
        return self._session_id

    def publish(self, frame: PublishedFrame) -> None:
        """JPEG とメタデータを一つの Zenoh Sample として送信する。

        Args:
            frame: 非同期queueから渡されたJPEGフレーム。

        Returns:
            なし。

        Raises:
            RuntimeError: close後に呼び出された場合。
            ValueError: メタデータが通信契約に適合しない場合。

        Notes:
            put の正常終了は受信側への配達確認を意味しない。
        """
        if self._closed:
            raise RuntimeError("終了済みZenoh Publisherは再利用できません")
        attachment = build_metadata_attachment(
            frame,
            settings=self._settings,
            session_id=self._session_id,
            timestamp=self._clock,
        )
        self._publisher.put(
            frame.jpeg_payload,
            encoding=FrameEncoding.JPEG,
            attachment=attachment,
        )
        if frame.initial_bbox is not None and self._settings.initial_bbox_key:
            bbox_key = f"{self._settings.initial_bbox_key}/{'/'.join(self._key.split('/')[-3:])}"
            self._session.put(bbox_key, json.dumps(list(frame.initial_bbox)).encode())

    def close(self) -> None:
        """Publisher を解除してからセッションを閉じる。

        Args:
            なし。

        Returns:
            なし。

        Notes:
            複数回呼び出しても解放処理は一度だけ行う。Publisher の解除に
            失敗した場合もセッションの解放を試み、元の例外を送出する。
        """
        if self._closed:
            return
        try:
            try:
                self._publisher.undeclare()
            except Exception:
                try:
                    self._session.close()
                except Exception:
                    LOGGER.exception("undeclare失敗後のZenoh Session解放にも失敗しました")
                raise
            self._session.close()
        finally:
            self._closed = True

    def __enter__(self) -> ZenohFramePublisher:
        """with開始時にPublisherを返す。

        Args:
            なし。

        Returns:
            このZenoh Publisher。
        """
        return self

    def __exit__(
        self,
        exception_type: type[BaseException] | None,
        exception: BaseException | None,
        traceback: object | None,
    ) -> None:
        """with終了時にPublisherとSessionを解放する。

        Args:
            exception_type: 発生した例外の型。
            exception: 発生した例外。
            traceback: 例外発生箇所。

        Returns:
            なし。
        """
        self.close()
