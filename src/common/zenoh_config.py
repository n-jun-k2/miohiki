"""IO_ENV と Track_ENV が使う Zenoh 接続設定。"""

import json

import zenoh


def make_config(*, connect_endpoint: str = "", listen_endpoint: str = "") -> zenoh.Config:
    """明示的な接続先と SHM を有効にした peer 設定を作る。

    Args:
        connect_endpoint: 接続先。空文字なら設定しない。
        listen_endpoint: 待受先。空文字なら設定しない。
    Returns:
        セッションに渡す Zenoh 設定。
    """
    config = zenoh.Config()
    config.insert_json5("mode", '"peer"')
    config.insert_json5("scouting/multicast/enabled", "false")
    config.insert_json5("scouting/gossip/enabled", "false")
    config.insert_json5("transport/shared_memory/enabled", "true")
    config.insert_json5("transport/shared_memory/transport_optimization/enabled", "true")
    if listen_endpoint:
        config.insert_json5("listen/endpoints", json.dumps([listen_endpoint]))
    if connect_endpoint:
        config.insert_json5("connect/endpoints", json.dumps([connect_endpoint]))
    return config
