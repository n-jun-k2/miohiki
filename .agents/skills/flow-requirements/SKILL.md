---
name: flow-requirements
description: ユーザーとのヒアリングと専門 Agent のレビューで MOT の要求や要件を整理するときに使う。
---

自然文の議題または既存 Markdown ファイルのパスを受け取る。既存システムや資料がある場合は、導入した `project-discovery` を使って既存の根拠を先に確認し、事実・仮定・未決・提案を分ける。その後も既存フローどおり、ユーザーへのヒアリングと専門 Agent のレビューを行い、目的、利用者、ユースケース、スコープ、制約、受け入れ条件を整理する。不明点を質問し、既存合意、タスク承認範囲内の具体化、未決事項を区別する。

実装可能な要件定義書を求める場合は、整理した要求を `requirements-engineering` に渡す。要件 ID 付きの機能要件、測定方法と合意値または未決理由を記録した非機能要件、アクターと権限、業務ルール、例外、Given/When/Then の受け入れ条件、目的・要件・リスク・テストの追跡表を作る。`docs/requirements/requirements-specification-template.md` はひな形として読み、直接上書きしない。作業中の草案・未決要件はタスクの `worklog/tasks/issue-{番号}-{要約}/` に保存する。合意済み要件は必要に応じてレビュー後に `docs/requirements/` へ確定版を保存する。根拠と状態を記録し、未決事項を推測で埋めず、依存する要件は未決またはブロックとして示す。

責務の境界: `flow-requirements` はヒアリング、専門レビュー、合意状態の管理、保存先の決定を担う。`project-discovery` は既存状況の根拠整理を、`requirements-engineering` は要件文書の構造化と追跡を担う。Issue 起票は `create-task` に渡す。承認と停止は `.codex/guidelines/approval-policy.md` に従う。

プロジェクトルートの `.agents/skills/references/discussion.md` を読み、その議論・記録手順を実行する。

入力：議題と必要な要件・決定のパス。出力：要件、根拠、未決事項の成果物。完了：合意と提案の区別と後続への参照先を示す。 タスク成果物の扱いは `.codex/guidelines/worklog-policy.md` に従う。
