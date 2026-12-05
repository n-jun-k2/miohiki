# 結論（方針承認済み・PoC未検証）

2026-11-28 にユーザーが Python 実装優先と pyverbs を第一候補とする方針を承認した。これは PoC 計画の承認であり、pyverbs の採用確定ではない。PoC は未検証のまま RDMA 側の実装を保留し、後続で Zenoh Query / Queryable を検証している。C 共通ライブラリ必須という前案は保留し、必要であれば ctypes や補助 C を比較する。正常系を確認した後に異常時の寿命と解放を検証し、更新時の整合性は別途検討する。

詳細は [技術選定レビュー](../../../docs/research/rdma-python-technology-review.md)。
