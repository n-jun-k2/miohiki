# Phase 0 統合結果（検討中）

詳細な環境・資料調査と比較は [調査報告書](../../reports/20261128_rdma_phase0.md) を参照する。ユーザー指定は RDMA One-Sided READ 主体、Producer 非待機、固定容量・上書き、複数 Consumer、共有 Volume/IPC なし。新規仕様書は末尾が途切れているため残りを確認中。Phase 0 は実装しない。

現在の WSL2 は RDMA デバイス未検出で、実行カーネルは `CONFIG_RDMA_RXE` 無効。独立コンテナ間 READ や ring の性能・整合性は未実証。デバイスの存在・WSL 全体の可否を一般化しない。

制御面の接続・descriptor 配布・認証と、RDMA READ のデータ面を分ける案。制御面に gRPC を残すか TCP/RDMA CM とするか、対象環境と要求で選ぶ。READ は Consumer のローカルバッファへ転送される。将来の独立 Backend と API は候補であり、現時点で確定しない。

Phase 1 は不変 bytes の 1 Producer/1 Consumer で接続・READ・バイト一致、Phase 2 で独立コンテナ、Phase 4 で非同期更新、Phase 5 で複数 Reader を検証する。どの段階も後段の安全性・性能を自動的に証明しない。

更新中の整合性は方式未決。CQ 成功や単純な version の前後比較だけでは保証しない。期限付き lease も遅延した操作の扱いを示さなければ成立しない。欠落・明示失敗・再試行を含め、対象 NIC/CPU/provider に対して根拠を示す。実装前に [未決事項](open-questions.md) とユーザー判断を確認する。
