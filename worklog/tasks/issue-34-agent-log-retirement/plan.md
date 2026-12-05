# Issue #34 作業計画

## 方針

`agent_log/` を最終的に削除する。既存の正本と記録を先に照合し、現行規則を `.codex/guidelines/`、要件・承認済み設計・研究を `docs/`、未承認案と作業過程を `worklog/` に集約する。重複文書は固有情報を正本または履歴へ統合し、重複だけを削除する。全参照を更新してから元ディレクトリを削除する。

## 手順

1. `research.md` のファイル分類と既存 worklog/docs の正本を照合する。承認・提案・保留・未検証の状態と出典が一致しない場合は時系列記録を調べて統合先に明記する。
2. Agent 運用・単体テスト規則を `.codex/guidelines/` に移し、ガイドライン索引を追加する。`AGENTS.md`、coding standards、`README.md`、各 `wf-*` Skill の参照を切り替える。
3. 現行要件を `docs/requirements/mot-project-overview.md` に移し、TAM 案を該当 requirements discussion の補助記録へ置く。
4. 承認済み Zenoh 移行計画を `docs/plans/` に移す。RDMA の承認計画と設計は既存 canonical docs と比較して必要な状態説明を統合する。技術候補レビューは `docs/research/`、詳細進捗・計測案・開発フロー旧提案は対応する `worklog/` に移す。
5. Markdown リンク・明示的なパス参照を `AGENTS.md`、README、`.agents/`、`.codex/`、`docs/`、全 `worklog/` で更新する。歴史的な本文の意味は保ち、参照切れを作らない。
6. 旧索引の機能を README と `.codex/guidelines/README.md` に分配し、正本の案内を保つ。参照更新完了後に旧ディレクトリを削除する。
7. `rg` で `agent_log/` のディレクトリ・パス参照が残らないこと、移管先へのリンクが存在すること、作業差分に無関係なソース変更がないことを確認する。`git diff --check` と独立レビューを行い、指摘に対応して再確認する。

## 完了条件

- [x] 15 ファイルすべての分類、移管・統合・削除理由を記録。
- [x] 現行運用規則の各正本を `.codex/guidelines/` に集約し参照更新。
- [x] 要件、承認済み計画/設計/研究、未承認案・履歴を状態を保って `docs/`・`worklog/` に移管。
- [x] 全ての有効な Markdown リンクと現行設定参照を更新。
- [x] 旧ディレクトリを削除し、README 等から現行規則・要件・作業記録へ辿れる。過去の `.txt` 原文に引用された旧パス表記は履歴資料として保持。
- [x] `git -c core.whitespace=cr-at-eol diff --check`、リンク確認、独立レビューを完了。
- [x] commit、push、PR作成を実施し、CI結果を記録。
- [x] 追加リンク修正の commit・push と最新 head の CI 結果（run #32 成功）を確認。
