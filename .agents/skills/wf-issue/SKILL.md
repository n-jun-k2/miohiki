---
name: wf-issue
description: 既存の Issue 起票依頼を create-task に引き継ぐ。
---

Issue の調査・再利用・タスク定義・承認・作成は `.agents/skills/create-task/SKILL.md` を参照し実行する。独自の起票手順やテンプレートを定義しない。

入力：Issue 起票依頼。出力・完了条件：`create-task` の結果を返す。 タスク成果物の扱いは `.codex/guidelines/worklog-policy.md` に従う。
