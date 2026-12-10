"""Issue #18/#45契約に沿って画像SampleをZenohへ送信する。"""

from __future__ import annotations

import json
import logging
import re
import uuid
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timezone
from enum import IntEnum, StrEnum
from typing import Literal, NotRequired, Protocol, TypedDict

import zenoh

from io_env.annotated_publisher import PublishedFrame, SourceTime


LOGGER = logging.getLogger(__name__)


class AnnotatedFrameKey(StrEnum):
    """描画済みフレームのZenoh key prefix。"""

    PREFIX = "miohiki/io-env/annotated-frames/v1"


class FrameIdentity(StrEnum):
    """固定のIO_ENV画像stream identity。"""

    IO_ENV = "io-env"
    VIDEO = "video"
    VIEWER = "viewer"


class FrameEncoding(StrEnum):
    """JPEG SampleのZenoh encoding。"""

    JPEG = "image/jpeg"


class OverlayProfile(StrEnum):
    """Sample画像の描画状態。"""

    BBOX_AND_TRACK_ID = "bbox+track_id"
    RAW_FRAME = "raw"


class PathService(StrEnum):
    """path eventに記録する論理サービス名。"""

    IO_ENV = "io_env"


class PathAction(StrEnum):
    """IO_ENVがpathへ記録するイベント。"""

    PUBLISH = "publish"


class ZenohSetting(IntEnum):
    """Wire contractとZenoh設定の固定上限。"""

    SCHEMA_VERSION = 1
    MAXIMUM_IDENTIFIER_CHARACTERS = 64
    MAXIMUM_PATH_EVENTS = 32
    MAXIMUM_PATH_BYTES = 5 * 1024
    INITIAL_PATH_EVENT_COUNT = 1
    UINT64_MAX = (1 << 64) - 1


class TimestampFormat(StrEnum):
    """契約で使用するUTC RFC3339 timestampの固定要素。"""

    UTC_SUFFIX = "Z"
    RFC3339_UTC_PATTERN = (
        r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}"
        r"(?:\.\d+)?Z$"
    )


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


class ClockSync(TypedDict):
    """source clockのUTC同期情報。"""

    state: Literal["synced", "unsynced", "unknown"]
    uncertainty_ns: int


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


@dataclass(frozen=True)
class FramePublisherSettings:
    """IO_ENVの論理IDとZenoh接続先。"""

    io_env_id: str
    camera_id: str
    connect_endpoint: str = ""
    listen_endpoint: str = ""
    overlay_profile: OverlayProfile = OverlayProfile.BBOX_AND_TRACK_ID


def is_valid_identifier(identifier: str) -> bool:
    """keyに使えるASCII IDか判定する。

    Args:
        identifier: 検証する論理ID。

    Returns:
        ASCIIの英数字、underscore、hyphenだけで構成されたIDならTrue。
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
        session_id: このPublisher process固有のUUIDv4。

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
        f"{AnnotatedFrameKey.PREFIX}/{settings.io_env_id}/"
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
    """multicast discoveryを止めたpeer設定を作る。

    Args:
        settings: 任意のlisten/connect endpoint。

    Returns:
        Zenoh Sessionを開く設定。
    """
    config = zenoh.Config()
    config.insert_json5("mode", '"peer"')
    config.insert_json5("scouting/multicast/enabled", "false")
    config.insert_json5("scouting/gossip/enabled", "false")
    config.insert_json5("transport/shared_memory/enabled", "false")
    if settings.listen_endpoint:
        config.insert_json5(
            "listen/endpoints", json.dumps([settings.listen_endpoint])
        )
    if settings.connect_endpoint:
        config.insert_json5(
            "connect/endpoints", json.dumps([settings.connect_endpoint])
        )
    return config


def build_path_event(timestamp: datetime) -> PathEvent:
    """IO_ENV publish試行をUTC millisecondで表す。

    Args:
        timestamp: Send API呼出し直前に採る時刻。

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
    """JPEG frameに対応するcompact JSON metadata attachmentを作る。

    Args:
        frame: JPEG payload、連番、source time、寸法。
        settings: IO_ENVとcameraの論理ID。
        session_id: Publisher processのUUIDv4。
        timestamp: publish直前のUTC時刻、またはその時刻を得る関数。

    Returns:
        UTF-8 compact JSON attachment bytes。

    Raises:
        ValueError: identity、frame値、path上限が不正な場合。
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
    """source timeがIssue #18のtagged shapeを持つか確認する。

    Args:
        source_time: metadataへ入れるdomain付き時刻。

    Returns:
        なし。

    Raises:
        ValueError: kindまたは必要fieldの型が不正な場合。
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
    """UTC RFC3339 timestampかを判定する。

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
    """Zenoh Sessionと固定keyのPublisherを再利用する送信先。"""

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
            clock: publish時刻を返す関数。
            session_id_factory: stream session IDを生成する関数。

        Returns:
            なし。

        Raises:
            Exception: SessionまたはPublisher宣言に失敗した場合。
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

    @property
    def session_id(self) -> str:
        """現在のPublisher process固有のUUIDv4を返す。

        Args:
            なし。

        Returns:
            publisher_session_id。
        """
        return self._session_id

    def publish(self, frame: PublishedFrame) -> None:
        """JPEGとmetadataを一つのZenoh Sampleとして送る。

        Args:
            frame: 非同期queueから渡されたJPEGフレーム。

        Returns:
            なし。

        Raises:
            RuntimeError: close後に呼び出された場合。
            ValueError: metadataがwire contractに適合しない場合。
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

    def close(self) -> None:
        """PublisherとSessionを解放する。

        Args:
            なし。

        Returns:
            なし。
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
