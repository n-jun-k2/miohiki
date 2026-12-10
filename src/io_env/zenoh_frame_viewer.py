"""Zenoh経由で受信したIO_ENV画像をウィンドウに表示する。"""

from __future__ import annotations

import os
from enum import IntEnum, StrEnum

import cv2
import numpy as np
import zenoh

from io_env.zenoh_publisher import (
    AnnotatedFrameKey,
    FrameIdentity,
    FramePublisherSettings,
    make_zenoh_config,
)


class ViewerSetting(IntEnum):
    """受信表示の固定待機時間。"""

    IDLE_WAIT_MILLISECONDS = 10
    KEY_CODE_MASK = 0xFF


class ViewerKey(IntEnum):
    """Viewerで受け付ける終了キー。"""

    QUIT = ord("q")


class ViewerEnvironment(StrEnum):
    """Viewerが読み取る環境変数名。"""

    CONNECT_ENDPOINT = "ZENOH_CONNECT"


class ViewerWindow(StrEnum):
    """受信画像を表示するウィンドウ名。"""

    IMAGE = "IO_ENV image from Zenoh"


def main() -> int:
    """Zenohから画像を受信し、qキーで終了する。

    Args:
        なし。

    Returns:
        Viewerの終了コード。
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
    raise SystemExit(main())
