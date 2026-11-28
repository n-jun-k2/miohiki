# Round 1（実施）
- software_architect: 制御接続と READ データ面を分離し、epoch・rkey を扱う案。再接続・MR・ネットワークは環境依存。Phase 0 に実機検証を含めた点は Round 3 で撤回。出典: rdma_post_read、ibv_post_send の各 man page。
- algorithm_engineer: 固定 bytes の READ と、将来の slot 世代・整合性確認を候補に提示。ただし後者は NIC/CPU の根拠なしに正しさを保証しない。出典: NVIDIA RDMA guide。
- evaluation_specialist: bytes 一致、再起動と複数 reader、gRPC 比較、競合ストレスを提案。試験のフェーズは Round 3 で修正。出典: rdma-core MR man page、perftest、同期の研究。
