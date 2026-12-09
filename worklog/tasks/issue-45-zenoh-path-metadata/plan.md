# Issue #45 設計計画

## 対象と依存

- 対象: `path` 履歴のJSON契約、event意味、時刻と配列順、Sampleからの伝播、分岐、サイズ上限、#19/#20への引継ぎ。
- 依存資料: Issue #45、Issue #18の作業資料、Issue #19のPublisher task。
- Issue #18はIssue上の完了状態とローカル設計資料の「提案」表記に差異がある。承認済み実装契約として扱えるかは未確認として記録する。
- Issue #45の範囲外: Publisher/Consumer/REC_ENV/Zenoh実装、#18や#16の変更。

## 手順

1. Issue本文とlocal contextを照合し、設計前提と矛盾を抽出する。
2. software_architect、requirements_analyst、critical_reviewerでRound 1を独立実施する。
3. 各意見を相互共有しRound 2レビュー、指摘を対象者へ返しRound 3再検討する。
4. 最小案を統合しcritical_reviewerの独立最終レビューを受け、重大指摘は最大1回再検討する。
5. 提案・合意・未決を分けて `design.md` と議論ログへ記録する。
6. 設計文書・task記録の整合を確認し、Issue #45 scope内で検証可能な確認を行う。

## 完了条件

- Issue #45のDone Whenに対応するJSON例、semantics、時刻/順序、伝播/分岐、上限、#19/#20引継ぎが明記されている。
- 3ラウンドの議論と独立critical review、重大指摘への処置、未決事項が記録されている。
- コード・設定・Publisher/Consumer実装は変更しない。
