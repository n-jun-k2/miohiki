"""IO_ENV Zenoh連続配信契約のテスト。"""

from __future__ import annotations

import json
import threading
from datetime import datetime, timezone
from dataclasses import replace
from typing import Protocol
from unittest.mock import Mock

import cv2
import numpy as np
import pytest

from io_env import main as io_main
from io_env.annotated_publisher import (
    AnnotatedFramePublisher,
    CaptureUtcSourceTime,
    ClockSync,
    PublishedFrame,
    UnknownSourceTime,
)
from common.bbox import parse_bbox_input
from common.zenoh_publisher import (
    FramePublisherSettings,
    OverlayProfile,
    ZenohFramePublisher,
    build_frame_key,
    build_metadata_attachment,
    make_zenoh_config,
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
        self.bbox_puts: list[tuple[str, bytes]] = []
        self.closed = False

    def put(self, key: str, payload: bytes) -> None:
        """専用入力先への配信を記録する。

        Args:
            key: 配信先。
            payload: BBOX の JSON。
        Returns:
            なし。
        """
        self.bbox_puts.append((key, payload))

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


def test_custom_frame_prefix() -> None:
    """指定した接頭辞に配信元識別子を付ける。

    Args:
        なし。
    Returns:
        なし。
    """
    configured = replace(settings, frame_key="custom/frames")
    assert build_frame_key(configured, session_id) == f"custom/frames/io-a/cam-1/{session_id}"
session_id = "123e4567-e89b-42d3-a456-426614174000"
event_time = datetime(2026, 12, 9, 1, 2, 3, 456000, tzinfo=timezone.utc)


def test_subscribe_only_latest_result_for_same_stream(monkeypatch: pytest.MonkeyPatch) -> None:
    """自分の配信元に対応する結果キーを購読する。

    Args:
        monkeypatch: Zenoh セッションの差し替え。
    Returns:
        なし。
    """
    session = Mock()
    monkeypatch.setattr("common.zenoh_publisher.zenoh.open", lambda config: session)
    publisher = ZenohFramePublisher(settings, session_id_factory=lambda: session_id)
    try:
        publisher.declare_result_subscriber()
        key, handler = session.declare_subscriber.call_args.args
        assert key == f"miohiki/track-env/results/v1/lightfc/io-a/cam-1/{session_id}"
        assert type(handler).__name__ == "RingChannel"
    finally:
        publisher.close()

bbox_delivery_cases = [
    ("中央の既定BBOX", ("", "", "", ""), {"x_px": 6, "y_px": 3, "width_px": 4, "height_px": 2}, "miohiki/io-env/initial-bbox/v1"),
    ("指定先にBBOXを配信", ("1", "2", "4", "3"), {"x_px": 1, "y_px": 2, "width_px": 4, "height_px": 3}, "custom/bbox"),
    ("入力先が空ならBBOXを配信しない", ("1", "2", "4", "3"), {"x_px": 1, "y_px": 2, "width_px": 4, "height_px": 3}, ""),
]


@pytest.mark.parametrize("case,values,expected,prefix", bbox_delivery_cases, ids=[c[0] for c in bbox_delivery_cases])
def test_frame_and_initial_bbox_are_published_together(
    case: str,
    values: tuple[str, str, str, str],
    expected: dict[str, int],
    prefix: str,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """入力画像と選択した初期 BBOX を同じ Sample に渡す。

    Args:
        case: ケース名。
        values: BBOX 設定の入力文字列。
        expected: 送信する BBOX の期待値。
        prefix: 初期 BBOX の配信先。
        monkeypatch: Zenoh と画面表示の代替に使う fixture。

    Returns:
        なし。
    """
    entity = MemoryEntity()
    received = threading.Event()
    original_put = entity.put

    def record_put(payload: bytes, *, encoding: str, attachment: bytes) -> None:
        """Sample を記録し、送信処理の完了を通知する。

        Args:
            payload: JPEG バイト列。
            encoding: 画像の符号化形式。
            attachment: メタデータ。

        Returns:
            なし。
        """
        original_put(payload, encoding=encoding, attachment=attachment)
        received.set()

    entity.put = record_put
    session = MemorySession(entity)
    monkeypatch.setattr("common.zenoh_publisher.zenoh", ZenohStub(session))
    display = Mock()
    display.waitKey.return_value = -1
    monkeypatch.setattr(io_main, "cv2", display)
    image = np.full((8, 16, 3), 100, dtype=np.uint8)
    capture = Mock()
    capture.read.side_effect = [(True, image), (False, None)]

    with ZenohFramePublisher(replace(settings, initial_bbox_key=prefix), clock=lambda: event_time, session_id_factory=lambda: session_id) as zenoh_publisher:
        with AnnotatedFramePublisher(publisher=zenoh_publisher) as frame_publisher:
            io_main.display_frames(capture, 1, frame_publisher, parse_bbox_input(*values))
            assert received.wait(timeout=2), case

    assert len(entity.puts) == 1, case
    jpeg, encoding, attachment = entity.puts[0]
    decoded = cv2.imdecode(np.frombuffer(jpeg, dtype=np.uint8), cv2.IMREAD_COLOR)
    assert decoded is not None and decoded.shape == image.shape, case
    assert encoding == "image/jpeg", case
    metadata = json.loads(attachment)
    assert metadata["initial_bbox"] == expected, case
    if prefix:
        assert len(session.bbox_puts) == 1, case
        bbox_key, bbox_payload = session.bbox_puts[0]
        assert bbox_key == f"{prefix}/io-a/cam-1/{session_id}", case
        assert json.loads(bbox_payload) == list(expected.values()), case
    else:
        assert session.bbox_puts == [], case
    assert metadata["frame_seq"] == 0, case
    assert metadata["publisher_session_id"] == session_id, case
    assert (metadata["io_env_id"], metadata["camera_id"]) == ("io-a", "cam-1"), case


shm_cases = [("SHM設定を有効にしてセッションとPublisherを開始する",)]


@pytest.mark.parametrize("case", shm_cases, ids=[c[0] for c in shm_cases])
def test_shm_configuration_and_real_session(case: str) -> None:
    """実 Zenoh 設定とセッションの初期化を確認する。

    Args:
        case: ケース名。

    Returns:
        なし。
    """
    config = make_zenoh_config(settings)
    assert json.loads(config.get_json("transport/shared_memory/enabled")) is True, case
    assert json.loads(config.get_json("transport/shared_memory/transport_optimization/enabled")) is True, case
    with ZenohFramePublisher(settings, session_id_factory=lambda: session_id) as publisher:
        assert publisher.session_id == session_id, case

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

    monkeypatch.setattr("common.zenoh_publisher.zenoh", ZenohStub())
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
    monkeypatch.setattr("common.zenoh_publisher.zenoh", ZenohStub(session))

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
    monkeypatch.setattr("common.zenoh_publisher.zenoh", ZenohStub(session))
    publisher = ZenohFramePublisher(settings)

    with pytest.raises(RuntimeError, match="undeclare failed"):
        publisher.close()
    publisher.close()

    assert session.closed, case
