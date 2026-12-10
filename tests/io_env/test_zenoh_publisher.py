"""IO_ENV Zenoh連続配信契約のテスト。"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Protocol

import pytest

from io_env.annotated_publisher import (
    CaptureUtcSourceTime,
    ClockSync,
    PublishedFrame,
    UnknownSourceTime,
)
from io_env.zenoh_publisher import (
    FramePublisherSettings,
    OverlayProfile,
    ZenohFramePublisher,
    build_frame_key,
    build_metadata_attachment,
    validate_source_time,
)


class MemoryEntity:
    """Zenoh Publisher操作とput引数を記録する。"""

    def __init__(self) -> None:
        """put payloadを記録する。"""
        self.puts: list[tuple[bytes, str, bytes]] = []
        self.undeclared = False

    def put(self, payload: bytes, *, encoding: str, attachment: bytes) -> None:
        """送信されたSampleを保存する。"""
        self.puts.append((payload, encoding, attachment))

    def undeclare(self) -> None:
        """解放状態を記録する。"""
        self.undeclared = True


class MemorySession:
    """Publisher宣言とSession寿命を記録する。"""

    def __init__(self, entity: MemoryEntity) -> None:
        """共有するPublisher entityを保存する。"""
        self.entity = entity
        self.declared_keys: list[str] = []
        self.closed = False

    def declare_publisher(self, key_expr: str, *, encoding: str) -> MemoryEntity:
        """keyを記録してPublisher entityを返す。"""
        self.declared_keys.append(key_expr)
        assert encoding == "image/jpeg"
        return self.entity

    def close(self) -> None:
        """Session解放状態を記録する。"""
        self.closed = True


class FailingUndeclareEntity(MemoryEntity):
    """Publisher undeclareに失敗するfake entity。"""

    def undeclare(self) -> None:
        """close失敗を発生させる。

        Args:
            なし。

        Returns:
            なし。

        Raises:
            RuntimeError: undeclare失敗。
        """
        raise RuntimeError("undeclare failed")


class FailingDeclareSession(MemorySession):
    """Publisher宣言に失敗するfake session。"""

    def declare_publisher(self, key_expr: str, *, encoding: str) -> MemoryEntity:
        """Publisher宣言失敗を発生させる。

        Args:
            key_expr: 宣言対象key。
            encoding: payload encoding。

        Returns:
            戻らない。

        Raises:
            RuntimeError: 宣言失敗。
        """
        raise RuntimeError("declare failed")

    def close(self) -> None:
        """解放状態を記録してからcleanup例外を返す。

        Args:
            なし。

        Returns:
            なし。

        Raises:
            RuntimeError: Session close失敗。
        """
        super().close()
        raise RuntimeError("session close failed")


class ZenohStub:
    """テスト用Zenoh module stub。"""

    class Config:
        """設定項目の挿入だけを受け取る。"""

        def insert_json5(self, key: str, value: str) -> None:
            """設定値を受け入れる。

            Args:
                key: 設定path。
                value: JSON5値。

            Returns:
                なし。
            """
            return None

    def __init__(self, session: MemorySession) -> None:
        """返却するsessionを保持する。

        Args:
            session: openから返すfake session。

        Returns:
            なし。
        """
        self.session = session

    def open(self, config: object) -> MemorySession:
        """fake sessionを返す。

        Args:
            config: Zenoh設定。

        Returns:
            fake session。
        """
        return self.session


class ZenohModule(Protocol):
    """テストで差し替えるzenohモジュールの必要操作。"""

    def open(self, config: object) -> MemorySession:
        """Sessionを開く。"""
        ...


settings = FramePublisherSettings(io_env_id="io-a", camera_id="cam-1")
session_id = "123e4567-e89b-42d3-a456-426614174000"
event_time = datetime(2026, 12, 9, 1, 2, 3, 456000, tzinfo=timezone.utc)

cases = [
    pytest.param(
        "unknown source_timeをtagged objectで保存する",
        UnknownSourceTime(kind="unknown"),
        {"kind": "unknown"},
        id="unknown source_timeをtagged objectで保存する",
    ),
]


@pytest.mark.parametrize("case,source_time,expected_source_time", cases)
def test_attachment_records_contract_and_publish_path(
    case: str,
    source_time: UnknownSourceTime,
    expected_source_time: dict[str, str],
) -> None:
    """attachmentにsource_timeとpublish pathを含める。"""
    frame = PublishedFrame(
        frame_seq=7,
        source_time=source_time,
        jpeg_payload=b"jpeg-frame",
        width_px=640,
        height_px=480,
    )

    attachment = build_metadata_attachment(
        frame,
        settings=settings,
        session_id=session_id,
        timestamp=event_time,
    )

    metadata = json.loads(attachment)
    assert metadata["source_time"] == expected_source_time, case
    assert metadata["path"] == [
        {"service": "io_env", "action": "publish", "at": "2026-12-09T01:02:03.456Z"}
    ], case
    assert metadata["frame_seq"] == 7, case
    assert (metadata["width_px"], metadata["height_px"]) == (640, 480), case


def test_attachment_marks_capture_image_as_raw() -> None:
    """描画前画像をrawとしてmetadataへ記録する。

    Args:
        なし。

    Returns:
        なし。
    """
    raw_settings = FramePublisherSettings(
        io_env_id="io-a",
        camera_id="cam-1",
        overlay_profile=OverlayProfile.RAW_FRAME,
    )
    frame = PublishedFrame(
        frame_seq=0,
        source_time=UnknownSourceTime(kind="unknown"),
        jpeg_payload=b"jpeg-frame",
        width_px=640,
        height_px=480,
    )

    attachment = build_metadata_attachment(
        frame,
        settings=raw_settings,
        session_id=session_id,
        timestamp=event_time,
    )

    assert json.loads(attachment)["overlay_profile"] == OverlayProfile.RAW_FRAME


validation_cases = [
    pytest.param(
        "上限64文字を超えるIDを拒否する",
        "x" * 65,
        id="上限64文字を超えるIDを拒否する",
    ),
]


@pytest.mark.parametrize("case,invalid_id", validation_cases)
def test_frame_key_rejects_invalid_identifiers(case: str, invalid_id: str) -> None:
    """不正なkey IDを拒否する。"""
    invalid_settings = FramePublisherSettings(io_env_id=invalid_id, camera_id="cam-1")
    with pytest.raises(ValueError, match="io_env_id"):
        build_frame_key(invalid_settings, session_id)
    assert invalid_id, case


source_time_cases = [
    pytest.param(
        "capture UTCのミリ秒RFC3339を許可する",
        CaptureUtcSourceTime(
            kind="capture_utc", timestamp="2026-12-09T01:02:03.456Z"
        ),
        True,
        id="capture UTCのミリ秒RFC3339を許可する",
    ),
    pytest.param(
        "capture UTCのマイクロ秒RFC3339を許可する",
        CaptureUtcSourceTime(
            kind="capture_utc", timestamp="2026-12-09T01:02:03.123456Z"
        ),
        True,
        id="capture UTCのマイクロ秒RFC3339を許可する",
    ),
    pytest.param(
        "小数秒なしのcapture UTCを許可する",
        CaptureUtcSourceTime(
            kind="capture_utc", timestamp="2026-12-09T01:02:03Z"
        ),
        True,
        id="小数秒なしのcapture UTCを許可する",
    ),
    pytest.param(
        "capture UTCにtimezoneがない値を拒否する",
        CaptureUtcSourceTime(
            kind="capture_utc", timestamp="2026-12-09T01:02:03.456"
        ),
        False,
        id="capture UTCにtimezoneがない値を拒否する",
    ),
    pytest.param(
        "RFC3339以外の区切り文字を拒否する",
        CaptureUtcSourceTime(
            kind="capture_utc", timestamp="2026-12-09 01:02:03.456Z"
        ),
        False,
        id="RFC3339以外の区切り文字を拒否する",
    ),
    pytest.param(
        "capture UTCの任意clock_syncを保持する",
        CaptureUtcSourceTime(
            kind="capture_utc",
            timestamp="2026-12-09T01:02:03.456Z",
            clock_sync=ClockSync(state="synced", uncertainty_ns=1000),
        ),
        True,
        id="capture UTCの任意clock_syncを保持する",
    ),
    pytest.param(
        "負のclock_sync uncertaintyを拒否する",
        CaptureUtcSourceTime(
            kind="capture_utc",
            timestamp="2026-12-09T01:02:03.456Z",
            clock_sync=ClockSync(state="synced", uncertainty_ns=-1),
        ),
        False,
        id="負のclock_sync uncertaintyを拒否する",
    ),
]


@pytest.mark.parametrize("case,source_time,valid", source_time_cases)
def test_capture_timestamp_validation(
    case: str, source_time: CaptureUtcSourceTime, valid: bool
) -> None:
    """capture UTCを規定のUTCミリ秒形式に限定する。"""
    if valid:
        validate_source_time(source_time)
    else:
        with pytest.raises(ValueError, match="tagged schema"):
            validate_source_time(source_time)
    assert case


def test_publish_timestamp_is_read_after_attachment_fields_are_prepared() -> None:
    """attachment内容の準備後にpath時刻を取得する。"""
    frame = PublishedFrame(
        frame_seq=7,
        source_time=UnknownSourceTime(kind="unknown"),
        jpeg_payload=b"jpeg-frame",
        width_px=640,
        height_px=480,
    )
    clock_calls = 0

    def read_clock() -> datetime:
        """固定時刻を返し、呼び出しを数える。"""
        nonlocal clock_calls
        clock_calls += 1
        return event_time

    attachment = build_metadata_attachment(
        frame,
        settings=settings,
        session_id=session_id,
        timestamp=read_clock,
    )

    assert clock_calls == 1, "時刻を一度だけ取得する"
    assert json.loads(attachment)["path"][0]["at"] == "2026-12-09T01:02:03.456Z"


def test_publisher_reuses_session_and_sends_payload_with_attachment(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """同じZenoh SessionとPublisherでSampleを送る。"""
    entity = MemoryEntity()
    session = MemorySession(entity)

    class ZenohStub:
        """open呼び出しを保存する簡易Zenohモジュール。"""

        class Config:
            """設定値の挿入を受け取る。"""

            def insert_json5(self, key: str, value: str) -> None:
                """構成項目の追加を受け入れる。"""
                return None

        def open(self, config: object) -> MemorySession:
            """同じSessionを返す。"""
            return session

    monkeypatch.setattr("io_env.zenoh_publisher.zenoh", ZenohStub())
    publisher = ZenohFramePublisher(
        settings,
        clock=lambda: event_time,
        session_id_factory=lambda: session_id,
    )
    frame = PublishedFrame(
        frame_seq=7,
        source_time=UnknownSourceTime(kind="unknown"),
        jpeg_payload=b"jpeg-frame",
        width_px=640,
        height_px=480,
    )

    publisher.publish(frame)
    publisher.close()

    assert len(session.declared_keys) == 1
    assert session.declared_keys[0] == publisher.key
    assert entity.puts[0][0:2] == (b"jpeg-frame", "image/jpeg")
    assert json.loads(entity.puts[0][2])["path"][0]["service"] == "io_env"
    assert entity.undeclared and session.closed


@pytest.mark.parametrize(
    "case",
    [pytest.param("Publisher宣言失敗時も元例外を保ってSessionを閉じる", id="Publisher宣言失敗時も元例外を保ってSessionを閉じる")],
)
def test_declare_failure_closes_session_and_preserves_original_error(
    case: str,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Publisher宣言失敗時にSessionを解放し、元例外を返す。

    Args:
        case: テストケース名。
        monkeypatch: Zenoh moduleを差し替えるfixture。

    Returns:
        なし。
    """
    entity = MemoryEntity()
    session = FailingDeclareSession(entity)
    monkeypatch.setattr("io_env.zenoh_publisher.zenoh", ZenohStub(session))

    with pytest.raises(RuntimeError, match="declare failed"):
        ZenohFramePublisher(settings)

    assert session.closed, case


@pytest.mark.parametrize(
    "case",
    [pytest.param("undeclare失敗時もSessionを閉じて再closeを安全にする", id="undeclare失敗時もSessionを閉じて再closeを安全にする")],
)
def test_undeclare_failure_closes_session_and_close_is_idempotent(
    case: str,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """undeclare失敗後もSessionを閉じ、close状態を確定する。

    Args:
        case: テストケース名。
        monkeypatch: Zenoh moduleを差し替えるfixture。

    Returns:
        なし。
    """
    entity = FailingUndeclareEntity()
    session = MemorySession(entity)
    monkeypatch.setattr("io_env.zenoh_publisher.zenoh", ZenohStub(session))
    publisher = ZenohFramePublisher(settings)

    with pytest.raises(RuntimeError, match="undeclare failed"):
        publisher.close()
    publisher.close()

    assert session.closed, case
