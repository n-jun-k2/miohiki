"""Zenoh フレームと初期座標の共通受信形式。"""

from __future__ import annotations

import json
from dataclasses import dataclass

import cv2
import numpy as np

from common.bbox import BoundingBox, validate_bbox_for_frame
from common.zenoh_enums import AnnotatedFrameKey, OverlayProfile, ZenohSetting

@dataclass(frozen=True)
class ReceivedFrame:
    """同一 Sample の復号画像、固定 BBOX とフレーム識別情報。"""

    image: np.ndarray
    bbox: BoundingBox | None
    stream_key: str
    frame_seq: int


def decode_sample(key: str, payload: bytes, attachment: bytes | None, frame_prefix: str = AnnotatedFrameKey.PREFIX) -> ReceivedFrame:
    """受信 Sample の画像と任意の初期座標を検証する。

    Args:
        key: 配信元を含む Zenoh キー。
        payload: JPEG のバイト列。
        attachment: 同一 Sample の JSON メタデータ。
        frame_prefix: 許可するフレームキーの接頭辞。

    Returns:
        復号済み画像と、そのフレームに対応する初期 BBOX・識別情報。

    Raises:
        ValueError: データが不正、または BBOX が画像と矛盾する場合。
    """
    try:
        metadata = json.loads(attachment) if attachment is not None else None
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise ValueError("attachment が JSON ではありません") from error
    if not isinstance(metadata, dict):
        raise ValueError("attachment は JSON object で指定してください")
    parts = key.split("/")
    identities = (metadata.get("io_env_id"), metadata.get("camera_id"), metadata.get("publisher_session_id"))
    if len(parts) < 4 or "/".join(parts[:-3]) != frame_prefix or tuple(parts[-3:]) != identities:
        raise ValueError("Zenoh key とフレームの識別情報が一致しません")
    if type(metadata.get("schema_version")) is not int or metadata["schema_version"] != ZenohSetting.SCHEMA_VERSION:
        raise ValueError("未対応の schema_version です")
    if metadata.get("overlay_profile") != OverlayProfile.RAW_FRAME:
        raise ValueError("未描画フレームではありません")
    seq = metadata.get("frame_seq")
    if type(seq) is not int or not 0 <= seq <= ZenohSetting.UINT64_MAX:
        raise ValueError("frame_seq が不正です")
    bbox_data = metadata.get("initial_bbox")
    if not payload:
        raise ValueError("画像 payload が空です")
    image = cv2.imdecode(np.frombuffer(payload, dtype=np.uint8), cv2.IMREAD_COLOR)
    if image is None:
        raise ValueError("JPEG を復号できません")
    image_height, image_width = image.shape[:2]
    if type(metadata.get("width_px")) is not int or type(metadata.get("height_px")) is not int or (image_width, image_height) != (metadata["width_px"], metadata["height_px"]):
        raise ValueError("画像の寸法とメタデータが一致しません")
    bbox = None
    if bbox_data is not None:
        if not isinstance(bbox_data, dict):
            raise ValueError("初期 BBOX が不正です")
        values = tuple(bbox_data.get(name) for name in ("x_px", "y_px", "width_px", "height_px"))
        if any(type(value) is not int for value in values):
            raise ValueError("初期 BBOX は整数で指定してください")
        bbox = values
        validate_bbox_for_frame(bbox, image_width, image_height)
    return ReceivedFrame(image, bbox, key, seq)
