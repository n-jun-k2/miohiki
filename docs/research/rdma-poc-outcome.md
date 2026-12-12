# RDMA PoC の調査結果と Zenoh 移行

2026-11-28 の検証時点で、RDMA による双方向 READ は実装・検証を完了していない。ユーザー指示により、不要な RDMA 実行コード・Docker 依存・Compose 設定を削除し、調査・設計記録は保持する。

## 確認した制約と失敗

- WSL 環境には `/dev/infiniband` がなく、デバイス認識・登録・接続・通信・正常解放を検証できなかった。これは RDMA 全般が不可能であることを意味しない。
- Python 3.9.25 と Debian 13 の一時環境では、rdma-core v44.0 / Cython 0.29.37 のビルドツリーから `pyverbs.cmid` を import できた。デバイス操作やコンテナ間通信は未確認。
- PyPI 版 pyverbs 57.0 は Python 3.10 以上を要求し、Python 3.9 では依存解決できなかった。
- Python 3.12 では、PyPI 版 57.0・59.0 と当時の Cython 3.3.2 の組合せでビルドエラーが発生。59.0 を Cython 3.0.12 でビルドした場合も、実行時 libibverbs の `IBVERBS_PRIVATE_59` 不一致により import できなかった。
- Python 3.12 / rdma-core v44.0 / Cython 3.0.12 でも Cython の関数ポインター例外仕様の不一致が発生した。上記は試した組合せの結果であり、他の組合せを否定するものではない。

これらの環境依存性を踏まえ、現在は TCP/IP 上の Zenoh Query / Queryable を検証する。既存の RDMA 計画・設計・詳細ログは履歴として残し、移行後の仕様と区別する。

詳細は [当時の調査記録](https://github.com/n-jun-k2/miohiki/blob/f58ee48194f758cec9a1d2a3e399da98e4de1ca3/worklog/reports/20261128_rdma-pull-poc-progress.md) と [Zenoh 移行計画](../plans/zenoh-container-data-sharing.md) を参照。
