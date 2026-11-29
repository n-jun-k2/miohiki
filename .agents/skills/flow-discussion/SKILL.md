---
name: flow-discussion
description: 指定された議題について複数の専門 Agent が独立検討・相互レビュー・再検討するときに使う。
---

自然文の議題または既存 Markdown ファイルのパスを受け取る。議題と選択肢を定め、必要な専門 Agent を選択し、根拠と対立点が追跡できる結論に統合する。

プロジェクトルートの `.agents/skills/references/discussion.md` を読み、その議論・記録手順を実行する。

入力：議題と資料のパス。出力：議論の結論・根拠・未決事項の成果物。完了：必要な検討とレビューの状態を示す。 タスク成果物の扱いは `.codex/guidelines/worklog-policy.md` に従う。
