# Issue #34: refactor: agent_logを廃止し、規約と記録を整理する

Issue: https://github.com/n-jun-k2/miohiki/issues/34
取得・同期: 2026-12-05 21:40 JST

## Goal

`agent_log/` と `.codex/guidelines/` の役割を分離し、最終的に `agent_log/` ディレクトリをなくす。現行ルールを `.codex/guidelines/` 等の適切な正本へ移し、要件・技術記録・提案履歴は意味と状態を保って `docs/` または `worklog/` へ整理し、参照先を更新する。

## Context Pointers

- `AGENTS.md`：現行ルールと `agent_log` 参照。
- `../../../.codex/guidelines/README.md`：現行索引。
- `.codex/guidelines/`：承認、Git、作業記録、コーディングの現行規約。
- `../../../.codex/guidelines/unit-test-policy.md`、`development-agent-policy.md`、`multi-agent-workflow.md`：現行運用ルール。
- `../../../docs/requirements/mot-project-overview.md` と技術記録・旧提案：合意・未決・履歴を含む。
- `README.md`、`.agents/skills/`、`.codex/`、`docs/`、`worklog/`：参照更新対象。

## Constraints

- Issue #32 の範囲に追加せず、独立した整理タスクとして扱う。
- ユーザー承認済み方針、未決事項、提案、履歴の区別と出典を保つ。
- 現行ルールを単に削除せず、適切な正本へ統合してから参照を切り替える。
- 価値ある調査・判断記録を失わない。重複・陳腐化した内容だけ根拠を記録して整理する。
- アプリケーションソースと機能動作を変更しない。
- PR の最終レビューとマージは人間が行う。

## Done When

- [ ] `agent_log/` の全ファイルを現行ルール・承認済み資料・提案/未決・履歴・重複/不要に分類し、各処置と移管先を作業記録に残す。
- [ ] 現行のテスト・Agent運用ルールを適切な `.codex/guidelines/` 等へ移し、正本を一つにする。
- [ ] 承認済み要件と技術調査は `docs/`、タスク経緯と旧案は対応する `worklog/` へ移管または既存記録へ統合し、状態と根拠を保つ。
- [ ] `AGENTS.md`、README、Skills、docs、worklog内の有効な参照を更新し、壊れたリンクがない。
- [ ] リポジトリ内に `agent_log/` 参照とディレクトリが残らず、現行ルールを正本から辿れる。
- [ ] `git diff --check`、参照先/リンク確認、独立レビューを実施し、指摘を対応または未解決として記録する。
- [ ] 作業結果をタスク記録とPRにまとめる。PRは人間のレビュー/マージ待ち。
