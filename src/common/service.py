"""サービスの起動確認用の共通処理。"""

import time


def run_service(name: str) -> None:
    print(f"{name} started", flush=True)
    while True:
        time.sleep(60)
