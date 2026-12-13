"""共通ログ設定の読み込み。"""

from logging.config import fileConfig
from pathlib import Path


def configure_logging() -> None:
    """共通設定ファイルからログ出力を設定する。

    Args:
        なし。

    Returns:
        なし。
    """
    fileConfig(Path(__file__).with_name("logging.ini"), disable_existing_loggers=False)
