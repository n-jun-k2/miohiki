# 実施計画

- Issue: #30
- 更新日時: 2026-12-02 11:26 JST

## 確認した状態

- Issue #30 は新規作成され、複数タスクの発見・一括承認・Issue作成・再開を対象とする。
- 最新mainは `d98542f`。Issue #27の承認正本 `.codex/guidelines/approval.md` とIssue #26の `wf-github-operation-approval` が含まれる。
- Issue #26はGitHub上でOpenだが、対応変更は最新mainに存在する。Issue自体のクローズは本タスクの対象外。
- メイン作業ツリーには既存の未追跡作業と今回の設計成果物があるため、`.worktrees/main-sync` の専用worktreeで作業する。

## 実施順

1. Issue本文の4項目を本ディレクトリの `task.md` に写し、設計結論と現行Skill・ガイドラインを調査記録にまとめる。
2. `flow-task-batch` Skillを新設し、調査、候補正規化、成果物、承認状態、起票、再開手順を定義する。
3. `create-task` から複数候補の依頼を `flow-task-batch` に案内し、単一タスクの既存手順を維持する。
4. `AGENTS.md`、`../../../.codex/guidelines/multi-agent-workflow.md`、`worklog-policy.md` の必要箇所だけ更新し、責務と成果物の正本を接続する。
5. 合成候補によるドライラン記録を作り、重複排除、部分承認、改訂再承認、部分調査、Issue作成結果不明時の状態遷移を確認する。GitHubへのIssue作成を使うテストは行わない。
6. 参照・Markdown・差分を確認し、独立レビューと指摘対応を行う。`task.md` と報告書をIssue本文・検証結果に同期する。
7. 承認範囲でコミット、push、PR作成、自己レビュー、CI確認を行う。マージは行わない。

## 対象ファイル案

- `.agents/skills/flow-task-batch/SKILL.md`（新規）
- `.agents/skills/create-task/SKILL.md`
- `.codex/guidelines/worklog-policy.md`
- `AGENTS.md`
- `../../../.codex/guidelines/multi-agent-workflow.md`
- `worklog/batches/README.md` またはSkill内の最小例（成果物書式の重複を避ける）
- `worklog/tasks/issue-30-batch-task-flow/` の計画・調査・検証・レビュー・報告記録

## 保留・リスク

- #26はOpenだが実装PR #29の内容がmainに入っている。新しい操作許可手順は追加せず、そのSkillを参照する。
- GitHubの検索0件は未作成の証拠とは限らない。結果不明時は自動再試行せず確認待ちとする。
- Issueの優先順位や単一/複数モードの切替に固定の件数閾値を設けない。
- この設計・Issue作成自体が、バッチIssue作成フローの実運用試験になったとは扱わない。
