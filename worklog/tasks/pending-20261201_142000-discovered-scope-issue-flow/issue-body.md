## Goal

開発Issueの作業中に現在の承認範囲外の課題・必要作業が判明した場合、現Issueの目的や完了条件を無断で広げず、重複を確認した上で別Issueとしてタスク化し、依存関係を記録して作業を継続できるフローを整備する。

## Context Pointers

- `AGENTS.md` の「タスクと作業ログ」：Issueを正本とする開発方針。
- `.agents/skills/flow-development/SKILL.md`：Issue起点の調査・実装・検証を統括する手順。
- `.agents/skills/create-task/SKILL.md` と `task-template.md`：Goal、Context Pointers、Constraints、Done Whenによるタスク定義。
- `.codex/guidelines/approval-policy.md`：承認範囲の変更と停止条件。
- `.codex/guidelines/worklog-policy.md`：Issue間の成果物、依存、作業記録の保存。

## Constraints

- 現在のIssueのGoal、Constraints、Done When、合意済み仕様を無断で変更しない。
- 範囲外課題は既存Issueを検索し、重複がなければ4項目テンプレートで独立したIssueにする。関係・前提・ブロッカーをIssue本文とタスク記録に残す。
- 新Issueの作成承認と、そのIssueの実行承認を区別する。明示されたタスク化指示に基づいてIssueは作成してよいが、別途承認がない新Issueの実装には着手しない。
- 新課題に直接依存しない現在Issueの作業は継続し、完了条件が依存で未達の場合はその項目と理由を明記する。
- 新要件が現Issueの目的・範囲を変える場合、既存Issueを更新する前にユーザーの判断を求める。

## Done When

- [ ] `flow-development` に範囲外課題の検出、分離、Issue検索・作成、依存記録、現在タスクの継続／停止判断を追加する。
- [ ] `create-task` に開発中に発見された課題のタスク化方法と、既存Issue再利用・重複防止を反映する。
- [ ] `AGENTS.md` に現Issueの範囲維持と範囲外課題の別Issue化方針を記載する。
- [ ] タスク化承認と新Issueの実装承認を区別し、未承認の追加実装に進まないことを明文化する。
- [ ] 現在タスクに依存しない作業を継続し、依存で未達となるDone Whenを記録する規則を明記する。
- [ ] 変更した文書間の用語・手順・承認ルールに矛盾がないことを確認し、検証結果を記録する。
