# create-task の複数タスク洗い出し・一括承認フロー

## 状態

- 種別: Issue に属さない設計検討
- 実施日: 2026-12-02
- 状態: 設計提案。ユーザー承認・実装は未実施。

## 議題

引継ぎ資料 §17–19 を参考に、miohiki の `create-task` を起点とする複数タスクの調査、候補統合、一括承認、GitHub Issue 化、部分成功・中断後の再開を設計する。

## 範囲

- 既存 `create-task` の責務との差分
- 非同期・並列調査、調査成果物、タスク重複排除と依存
- `tasks.md` / `approval.md` の役割と書式
- 部分承認、保留、修正、再開、Issue 作成時の重複防止
- Agent / Skill / 共通規約の境界と最小検証

実装、GitHub Issue の新規作成、Worktree による並列実装、Docker 実行制御は対象外。

## 参照資料

- 添付「参考開発環境の設計・運用に関する引き継ぎ資料」§17–19
- `.agents/skills/create-task/SKILL.md`、`.agents/skills/create-task/task-template.md`
- `.agents/skills/flow-development/SKILL.md`
- `.agents/skills/references/discussion.md`
- `.codex/guidelines/approval-policy.md`（現ローカル正本）
- `.codex/guidelines/worklog-policy.md`、`.codex/guidelines/git-workflow.md`
- `worklog/tasks/issue-9-artifact-workflow/`、`worklog/tasks/issue-10-task-approval-policy/`、`worklog/tasks/issue-21-discovered-issue-flow/`
- GitHub Issue #26「GitHub操作の独立確認エージェントを定義する」
- GitHub Issue #27「承認フローを集約し開発・調査タスクから参照する」

## 前提の区分

- **確認済み:** 現行 `create-task` は単一タスクの4項目定義、既存 Issue 検索、承認に応じた Issue 作成を扱う。
- **確認済み:** #9 は成果物連携、#10 はタスク単位の承認、#21 は範囲外課題の分離・重複防止・Issue作成と実装承認の分離を扱う。
- **確認済み:** ローカルの承認正本は `.codex/guidelines/approval-policy.md`。GitHub 上の #27 は `approval.md` への正本移行を記載し、#26 は GitHub 操作の独立確認を扱う。
- **提案:** 既存単一タスク経路を維持し、複数候補の依頼にだけ一括検討を適用する。
- **未決:** 複数タスク経路の Skill 境界、適用条件、GitHub 操作確認の具体的適用。
