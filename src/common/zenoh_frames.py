"""Zenoh Query / Queryable による固定フレームの共有。"""

import argparse
import hashlib
import json
import os
import struct
import threading
import time
from enum import Enum
from functools import partial
from pathlib import Path
from typing import Dict, List, Tuple, TypedDict, cast

import zenoh

class Resolution(str, Enum):
    """検証に使用する画像の解像度を表す。"""

    HD = "HD"
    FHD = "FHD"
    QHD = "QHD"


RESOLUTIONS = tuple(resolution.value for resolution in Resolution)
MAX_HEADER = 4096
HEADER_LENGTH_BYTES = struct.calcsize("!I")
FRAME_COUNT = 3
RETRY_INTERVAL_SECONDS = 0.05


class FrameHeader(TypedDict):
    """画像データに付与するメタデータを表す。"""

    id: str
    generation: int
    size: int
    sha256: str


FrameCollection = Dict[str, List[Tuple[str, bytes]]]


def encode_frame(frame_id: str, generation: int, frame_bytes: bytes) -> bytes:
    """画像と識別情報を長さ付きヘッダー形式に変換する。

    Args:
        frame_id: フレームの識別子。
        generation: 公開フレームの世代。
        frame_bytes: 画像のバイト列。

    Returns:
        ヘッダーと画像を結合したバイト列。
    """
    header: FrameHeader = {
        "id": frame_id,
        "generation": generation,
        "size": len(frame_bytes),
        "sha256": hashlib.sha256(frame_bytes).hexdigest(),
    }
    encoded_header = json.dumps(header, separators=(",", ":")).encode()
    return struct.pack("!I", len(encoded_header)) + encoded_header + frame_bytes


def decode_frame(payload: bytes) -> Tuple[FrameHeader, bytes]:
    """受信データのメタデータと画像を検証して返す。

    Args:
        payload: ヘッダーと画像を含む受信データ。

    Returns:
        検証済みのメタデータと画像のバイト列。
    """
    if len(payload) < HEADER_LENGTH_BYTES:
        raise ValueError("header is incomplete")
    length = struct.unpack("!I", payload[:HEADER_LENGTH_BYTES])[0]
    header_end = HEADER_LENGTH_BYTES + length
    if not 0 < length <= MAX_HEADER or len(payload) < header_end:
        raise ValueError("invalid header length")
    header = json.loads(payload[HEADER_LENGTH_BYTES:header_end])
    frame_bytes = payload[header_end:]
    if not isinstance(header, dict) or header.get("size") != len(frame_bytes):
        raise ValueError("invalid frame size")
    if not isinstance(header.get("id"), str) or type(header.get("generation")) is not int:
        raise ValueError("invalid frame metadata")
    if header.get("sha256") != hashlib.sha256(frame_bytes).hexdigest():
        raise ValueError("frame hash mismatch")
    return cast(FrameHeader, header), frame_bytes


def make_config(listen: str = "", connect: str = "") -> zenoh.Config:
    """指定された接続先を使う Zenoh の設定を作成する。

    Args:
        listen: 待ち受けるエンドポイント。空文字の場合は指定しない。
        connect: 接続先のエンドポイント。空文字の場合は指定しない。

    Returns:
        Zenoh セッション用の設定。
    """
    config = zenoh.Config()
    config.insert_json5("mode", '"peer"')
    config.insert_json5("scouting/multicast/enabled", "false")
    config.insert_json5("scouting/gossip/enabled", "false")
    config.insert_json5("transport/shared_memory/enabled", "false")
    if listen:
        config.insert_json5("listen/endpoints", json.dumps([listen]))
    if connect:
        config.insert_json5("connect/endpoints", json.dumps([connect]))
    return config


def load_frames(root: Path) -> FrameCollection:
    """指定ディレクトリから各解像度のフレームを読み込む。

    Args:
        root: 解像度別の画像ディレクトリを含むパス。

    Returns:
        解像度ごとのフレーム識別子と画像の一覧。
    """
    frames: FrameCollection = {}
    for resolution in RESOLUTIONS:
        frames[resolution] = []
        for index in range(1, FRAME_COUNT + 1):
            frame_id = f"{resolution}/frame_{index:03}.png"
            frames[resolution].append((frame_id, (root / frame_id).read_bytes()))
    return frames


def build_snapshot(frames: FrameCollection, generation: int, frame_offset: int = 0) -> Dict[str, bytes]:
    """指定世代の各解像度の公開データを作成する。

    Args:
        frames: 解像度ごとのフレーム一覧。
        generation: 公開フレームの世代。
        frame_offset: 最初に公開するフレームの位置。

    Returns:
        解像度をキーとする公開データ。
    """
    snapshot = {}
    for resolution, frame_list in frames.items():
        frame_id, frame_bytes = frame_list[(generation + frame_offset) % len(frame_list)]
        snapshot[resolution] = encode_frame(frame_id, generation, frame_bytes)
    return snapshot


class FrameStore:
    """公開中の不変フレームを更新と応答の間で共有する。"""

    def __init__(self, frames: FrameCollection, frame_offset: int = 0) -> None:
        """公開対象のフレームと初期スナップショットを保持する。

        Args:
            frames: 解像度ごとの公開対象フレーム。
            frame_offset: 最初に公開するフレームの位置。

        Returns:
            なし。
        """
        self._frames = frames
        self._frame_offset = frame_offset
        self._lock = threading.Lock()
        self._snapshot = build_snapshot(frames, 0, frame_offset)

    def update(self, generation: int) -> None:
        """指定世代のスナップショットへ切り替える。

        Args:
            generation: 切り替え先の世代。

        Returns:
            なし。
        """
        snapshot = build_snapshot(self._frames, generation, self._frame_offset)
        with self._lock:
            self._snapshot = snapshot

    def reply(self, query: zenoh.Query, *, key: str, resolution: str) -> None:
        """取得要求に対し現在のスナップショットを返す。

        Args:
            query: 応答対象の Zenoh クエリー。
            key: 応答に使用するキー。
            resolution: 取得する画像の解像度。

        Returns:
            なし。
        """
        with self._lock:
            payload = self._snapshot[resolution]
        with query:
            query.reply(key, payload)


def update_frames(store: FrameStore, stop: threading.Event, interval_seconds: float) -> None:
    """停止要求まで指定間隔で公開フレームを更新する。

    Args:
        store: 更新対象のフレームストア。
        stop: 更新処理の停止を通知するイベント。
        interval_seconds: 更新間隔（秒）。

    Returns:
        なし。
    """
    generation = 0
    while not stop.wait(interval_seconds):
        generation += 1
        store.update(generation)


def run_service(name: str) -> None:
    """環境設定を読み込みフレーム公開サービスを実行する。

    Args:
        name: 公開キーに使用するサービス名。

    Returns:
        なし。
    """
    frames = load_frames(Path(os.environ.get("DATA_DIR", "/data")))
    interval = float(os.environ.get("FRAME_INTERVAL", "2"))
    if interval <= 0:
        raise ValueError("FRAME_INTERVAL must be positive")
    frame_offset = int(os.environ.get("FRAME_OFFSET", "0"))
    store = FrameStore(frames, frame_offset)
    stop = threading.Event()

    config = make_config(os.environ.get("ZENOH_LISTEN", "tcp/0.0.0.0:7447"), os.environ.get("ZENOH_CONNECT", ""))
    with zenoh.open(config) as session:
        queryables = []
        for resolution in RESOLUTIONS:
            key = f"miohiki/{name}/{resolution}"

            callback = partial(store.reply, key=key, resolution=resolution)
            queryables.append(session.declare_queryable(key, callback))
        worker = threading.Thread(target=update_frames, args=(store, stop, interval), daemon=True)
        worker.start()
        print(f"{name} ready", flush=True)
        try:
            while True:
                time.sleep(60)
        finally:
            stop.set()
            worker.join()
            for queryable in queryables:
                queryable.undeclare()


def get_frame(session: zenoh.Session, service: str, resolution: str, timeout: float = 5.0) -> Tuple[FrameHeader, bytes]:
    """指定サービスのフレームを取得し、内容を検証して返す。

    Args:
        session: クエリーを発行する Zenoh セッション。
        service: 取得元のサービス名。
        resolution: 取得する画像の解像度。
        timeout: 取得を待つ最大時間（秒）。

    Returns:
        検証済みのメタデータと画像のバイト列。
    """
    deadline = time.monotonic() + timeout
    while True:
        remaining_seconds = deadline - time.monotonic()
        if remaining_seconds <= 0:
            raise TimeoutError("no frame reply before timeout")
        replies = list(session.get(f"miohiki/{service}/{resolution}", timeout=remaining_seconds))
        if len(replies) > 1:
            raise RuntimeError(f"expected one reply, received {len(replies)}")
        if replies:
            if replies[0].err is not None:
                raise RuntimeError(f"query failed: {replies[0].err}")
            return decode_frame(replies[0].ok.payload.to_bytes())
        time.sleep(min(RETRY_INTERVAL_SECONDS, max(0.0, deadline - time.monotonic())))


def main() -> None:
    """コマンドライン引数を読み取りフレーム取得を実行する。

    Args:
        なし。

    Returns:
        なし。
    """
    parser = argparse.ArgumentParser(description="Zenoh から画像を取得")
    parser.add_argument("service", choices=("service-a", "service-b"))
    parser.add_argument("resolution", choices=RESOLUTIONS)
    parser.add_argument("--connect", help="接続先（既定: 対象サービスの TCP 7447）")
    parser.add_argument("--timeout", type=float, default=5.0)
    args = parser.parse_args()
    with zenoh.open(make_config(connect=args.connect or f"tcp/{args.service}:7447")) as session:
        header, _ = get_frame(session, args.service, args.resolution, args.timeout)
        print(json.dumps(header, ensure_ascii=False))


if __name__ == "__main__":
    main()
