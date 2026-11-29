---
name: flow-design
description: 承認済み要件を基に専門 Agent とアーキテクチャ・設計候補を検討するときに使う。
---

自然文の議題または既存 Markdown ファイルのパスを受け取る。承認済み要件を確認し、構成、責務、インターフェース、障害や代替案を検討する。必要な要件が未承認なら設計の前提と未決定事項として示す。

プロジェクトルートの `.agents/skills/references/discussion.md` を読み、その議論・記録手順を実行する。

コードの設計・計画・実装・テスト・レビューでは `.codex/guidelines/coding-standards.md` を参照する。

入力：議題と要件・関連資料のパス。出力：設計候補、根拠、未決事項の成果物。完了：前提と後続へ渡す参照先を示す。 タスク成果物の扱いは `.codex/guidelines/worklog-policy.md` に従う。
