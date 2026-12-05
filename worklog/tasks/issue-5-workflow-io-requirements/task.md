# Issue 駆動ワークフローと IO_ENV 初期要件を整理する

Issue: #5 https://github.com/n-jun-k2/miohiki/issues/5
同期: 2026-11-29 Issue 作成時

## Goal

Issue を起点に作業を追跡できる開発ワークフローを整え、IO_ENV のデバイス単位構成と段階的開発の要件を記録する。

## Context Pointers

- `AGENTS.md`：共通ルール
- `.agents/skills/`：既存 Skill と新しいタスク定義
- `.codex/guidelines/git-workflow.md`：Git・PR 規約
- `../../../docs/requirements/mot-project-overview.md`：IO_ENV の現行方針
- `worklog/discussions/`：これまでの要件・設計検討

## Constraints

- IO_ENV の実装・Docker・依存関係は変更しない。
- 既存の作業ログを保全し、承認済み事項・提案・未決事項を区別する。
- 実 Issue 作成を伴うサンプル動作確認は別途承認が必要。
- 最終的な PR の承認・マージは人間が行う。

## Done When

- [ ] Issue 起点のタスク定義・実行・記録と Git 規約が整合している。
- [ ] IO_ENV の1デバイス1環境と初期要件が記録されている。
- [ ] Skill の形式・参照・架空タスクの確認結果と未検証事項が記録されている。
- [ ] 差分の独立レビューと必要な検証が完了し、PR で確認できる。
