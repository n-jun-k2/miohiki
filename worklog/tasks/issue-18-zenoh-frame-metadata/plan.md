# Issue #18 実施・検証計画

## 対象

調査資料と設計提案を作業記録に作成する。コード、Zenoh設定、Publisher/REC_ENV実装は変更しない。

## 手順

1. Issue本文、IO_ENV方針、Zenoh PoC、Issue #19/#20との境界を確認する。
2. Zenoh key/encoding/attachment、time semantics、UUID、clock/sequence、archive mappingを一次資料・ローカル要件で調べる。
3. metadata配置、identity/session、source time、gap/end、manifest/path案を比較する。
4. 専門Agent 3ラウンドを記録し、設計案を統合する。
5. 独立critical reviewと必要な修正を記録する。
6. Issue #18/task.mdのDone Whenを同期し、reportとPRへ提出する。

## 確認条件

- 各Done Whenが成果物への参照で満たされる。
- 複数source/camera/sessionのpath例が衝突しない。
- source time、publisher observed time、REC receive timeを分離する。
- best-effort delivery、unsynced clocks等の非保証を明記する。
- #16最新1枚仕様は変更しない。
