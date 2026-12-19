"""Zenoh 経由の画像配信を目視確認するデバッグ用ビューアー。

IO_ENV が配信する画像を受信・表示する。追跡処理には使用しない。
"""

from __future__ import annotations

import os

import cv2
import numpy as np
import zenoh

from common.logging_config import configure_logging
from io_env.enums.zenoh_frame_viewer import ViewerEnvironment, ViewerKey, ViewerSetting, ViewerWindow
from common.zenoh_publisher import (
    AnnotatedFrameKey,
    FrameIdentity,
    FramePublisherSettings,
    make_zenoh_config,
)


def main() -> int:
    """Zenoh の画像ストリームを購読し、受信 JPEG を表示する。

    Args:
        なし。

    Returns:
        q キーで終了した場合は 0。

    Raises:
        ValueError: ZENOH_CONNECT が指定されていない場合。

    Notes:
        対象キーに届いた Sample の payload を JPEG として復号する。
        復号できない画像は表示しない。attachment は表示に使用しない。
    """
    endpoint = os.environ.get(ViewerEnvironment.CONNECT_ENDPOINT, "")
    if not endpoint:
        raise ValueError(f"{ViewerEnvironment.CONNECT_ENDPOINT}を指定してください")

    settings = FramePublisherSettings(
        io_env_id=FrameIdentity.VIEWER,
        camera_id=FrameIdentity.VIEWER,
        connect_endpoint=endpoint,
    )
    config = make_zenoh_config(settings)
    key_expr = f"{AnnotatedFrameKey.PREFIX}/**"
    with zenoh.open(config) as session:
        with session.declare_subscriber(key_expr) as subscriber:
            try:
                while True:
                    sample = subscriber.try_recv()
                    if sample is not None:
                        frame = cv2.imdecode(
                            np.frombuffer(sample.payload.to_bytes(), dtype=np.uint8),
                            cv2.IMREAD_COLOR,
                        )
                        if frame is not None:
                            cv2.imshow(ViewerWindow.IMAGE, frame)
                    pressed_key = (
                        cv2.waitKey(ViewerSetting.IDLE_WAIT_MILLISECONDS)
                        & ViewerSetting.KEY_CODE_MASK
                    )
                    if pressed_key == ViewerKey.QUIT:
                        return 0
            finally:
                cv2.destroyAllWindows()


if __name__ == "__main__":
    configure_logging()
    raise SystemExit(main())
