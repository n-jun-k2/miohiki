# Round 1

- software_architect：制御面と READ を分離し、参照情報、寿命、ネットワーク名前空間、RXE の制約を整理。
- evaluation_specialist：共有画像の一致だけでは READ の証拠にならず、WR と CQ、受信データを対応させる必要があると指摘。
- 開発担当：Python バインディング、RDMA リソースの寿命、書込みの可視性、環境の再現性を未決定と指摘。

主要な根拠は対象文書、Compose、Dockerfile および rdma-core の `ibv_reg_mr.3`、`ibv_post_send.3`、`Documentation/pyverbs.md`、`Documentation/rxe.md`。
