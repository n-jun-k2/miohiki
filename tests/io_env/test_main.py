"""IO_ENV のエントリーポイントを検証する。"""

import subprocess
import sys

import pytest


cases = [("正常系：起動メッセージを表示して終了する", "IO_ENV started\n")]


@pytest.mark.parametrize("case,expected", cases, ids=[case[0] for case in cases])
def test_entrypoint(case: str, expected: str) -> None:
    """モジュール起動の終了状態と出力を確認する。

    Args:
        case: テストケース名。
        expected: 期待する標準出力。

    Returns:
        なし。
    """
    result = subprocess.run(
        [sys.executable, "-m", "io_env.main"], capture_output=True, text=True, check=False
    )
    assert result.returncode == 0, case
    assert result.stdout == expected, case
    assert result.stderr == "", case
