# 最終レビュー

critical_reviewer は図の READ 発行方向、固定領域の寿命、異常時の扱いを確認し、Critical は見当たらないと報告した。成功の判定には受信領域の別経路からの書き込みがないことも確認し、成功 completion と失敗 completion を区別する必要がある。nonce は READ 対象の領域に含める必要がある。
