---
name: flow-development
description: GitHub Issue を起点に調査・設計・実装・実験・検証と成果物の提出を統括する。
---

Issue 番号・URL を受け取り、Issue の Goal、Context Pointers、Constraints、Done When、承認範囲を確認する。自然文のみの場合は `create-task` に引き継ぎ、Issue の登録または再利用後に実行する。承認と停止は `.codex/guidelines/approval-policy.md`、GitHub Issue はタスク定義の正本とし、タスク記録は `.codex/guidelines/worklog-policy.md`、Git 操作は `.codex/guidelines/git-workflow.md` に従う。

1. 再開時は成果物と Git の状態を作業記録規約に従って照合する。後続へ必要な成果物のパスと参照目的・出力・担当を渡す。関連する要件・設計・実装を確認し、タスク種別と必要な Agent・Skill、実行範囲と検証条件を選ぶ。実施計画が必要なら `wf-plan` を使う。独立した部分作業だけを並列化し、出力先または編集担当を分離してメインが統合する。
2. 管理対象のファイルを変更する場合は `wf-branch` に従う。タスクの目的に応じ `flow-requirements`、`flow-design`、`flow-discussion`、`wf-implement`、`wf-test` 等を使用し作業する。不要な工程は省略する。未決事項に直接依存する部分のみ保留し、承認範囲の独立した作業を継続する。実装を目的とするタスクを計画だけで完了としない。
3. `wf-verify` と `wf-review` を使用し、必要な検証と実装者から独立したレビューを行う。指摘を対応し、必要な再検証・再レビューを行う。未実施や未検証を成功と扱わない。
4. 必要な成果物と簡潔な経緯をタスクディレクトリに記録し、検証結果に基づき Done When を確認・更新して Issue と `task.md` を同期する。タスク固有の報告は `wf-report` を使い `report.md` にまとめる。完了していない項目は残す。
5. 承認範囲で必要に応じ `wf-pr` に従い commit、push、PR、CI 確認を行う。PR・CI 等の結果が Done When に含まれる場合は結果を確認後に達成状況を再評価し、Issue と `task.md` を同期する。人間がマージする。

新たな承認が明示的に必要な操作以外で、既に承認された範囲を繰り返し確認しない。実行結果・未解決事項・Issue・PR を報告する。

入力：Issue と必要な成果物のパス。出力：変更・検証・レビュー・報告と必要な PR。完了：Done When を根拠付きで判定し、未達を明示する。 タスク成果物の扱いは `.codex/guidelines/worklog-policy.md` に従う。
