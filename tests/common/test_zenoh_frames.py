import struct
from typing import Type

import pytest

from common.zenoh_frames import build_snapshot, decode_frame, encode_frame


cases = [
    ("正常系：画像と世代を復元する", "HD/frame_001.png", 2, b"image"),
    ("境界値：空のデータを復元する", "empty", 0, b""),
]


@pytest.mark.parametrize("case,frame_id,generation,data", cases, ids=[case[0] for case in cases])
def test_frame_round_trip(case: str, frame_id: str, generation: int, data: bytes) -> None:
    """画像とメタデータを正しく復元できることを確認する。

    Args:
        case: テストケース名。
        frame_id: フレームの識別子。
        generation: 公開フレームの世代。
        data: 検証する画像のバイト列。

    Returns:
        なし。
    """
    header, result = decode_frame(encode_frame(frame_id, generation, data))
    assert (header["id"], header["generation"], result) == (frame_id, generation, data), case


cases = [
    ("異常系：ヘッダーが不完全", b"\x00", ValueError),
    ("異常系：長さが上限を超過", struct.pack("!I", 4097), ValueError),
    ("異常系：画像データが破損", encode_frame("frame", 0, b"image")[:-1] + b"X", ValueError),
    ("異常系：フレームIDが存在しない", struct.pack("!I", len(b'{"size":0}')) + b'{"size":0}', ValueError),
]


@pytest.mark.parametrize("case,payload,error", cases, ids=[case[0] for case in cases])
def test_invalid_frame(case: str, payload: bytes, error: Type[Exception]) -> None:
    """不正なフレームに対して例外が発生することを確認する。

    Args:
        case: テストケース名。
        payload: 不正な受信データ。
        error: 期待する例外の型。

    Returns:
        なし。
    """
    with pytest.raises(error):
        decode_frame(payload)


cases = [
    ("正常系：最初のフレームを選ぶ", 0, 0, "frame1", b"one"),
    ("正常系：次のフレームを選ぶ", 1, 0, "frame2", b"two"),
    ("境界値：末尾の次は先頭へ戻る", 2, 0, "frame1", b"one"),
    ("正常系：開始位置を変更する", 0, 1, "frame2", b"two"),
]


@pytest.mark.parametrize("case,generation,frame_offset,expected_id,expected_data", cases, ids=[case[0] for case in cases])
def test_snapshot_selection(case: str, generation: int, frame_offset: int, expected_id: str, expected_data: bytes) -> None:
    """世代に応じて公開フレームが選択されることを確認する。

    Args:
        case: テストケース名。
        generation: 検証する世代。
        frame_offset: 最初に公開するフレームの位置。
        expected_id: 期待するフレーム識別子。
        expected_data: 期待する画像のバイト列。

    Returns:
        なし。
    """
    frames = {"HD": [("frame1", b"one"), ("frame2", b"two")]}
    header, result = decode_frame(build_snapshot(frames, generation, frame_offset)["HD"])
    assert (header["id"], header["generation"], result) == (expected_id, generation, expected_data), case
