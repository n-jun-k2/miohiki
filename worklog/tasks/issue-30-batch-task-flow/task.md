# 複数タスクを一括洗い出し・承認してIssue化するフローを追加する

- Issue: #30
- URL: https://github.com/n-jun-k2/miohiki/issues/30
- 取得日時: 2026-12-02 11:18:13 JST
- 同期日時: 2026-12-02 11:18:13 JST

## Goal

既存 `create-task` の単一タスク経路を維持しながら、広い依頼から複数の独立候補を調査・整理し、タスク単位で一括承認した後にGitHub Issue化できるフローを追加する。部分承認・部分起票・中断後の再開で重複Issueを作らず、承認済みの範囲だけを実行できる状態にする。

## Context Pointers

- `.agents/skills/create-task/SKILL.md`、`.agents/skills/create-task/task-template.md`：現行の単一タスク定義・Issue作成。
- `.agents/skills/references/discussion.md`、`.agents/skills/flow-design/SKILL.md`：並行した専門検討と成果物。
- `.agents/skills/flow-development/SKILL.md`：Issue起点の実行・再開手順。
- `.codex/guidelines/approval.md`：承認と停止条件。
- `.agents/skills/wf-github-operation-approval/SKILL.md`：GitHub読み取り・Issue/PR作成の独立確認。
- `.codex/guidelines/worklog-policy.md`、`.codex/guidelines/git-workflow.md`：成果物とGitHub操作。
- `worklog/discussions/20261202-1050-create-task-batch/conclusion.md`：設計結論と未決事項。
- Issue #9、#10、#21：成果物管理・タスク承認・範囲外課題の既存方針。
- Issue #26：GitHub操作の独立確認。実装済み方針を再定義しない。

## Constraints

- 単一タスクは既存の `create-task` 経路で扱い、単純な依頼にバッチ手順を強制しない。
- 複数候補の調査は実装・作業記録、要件・設計、Issue・PRを対象とした独立した読み取り調査を並行できるようにする。調査は同一セッション内の並行実行とし、セッションを越えた継続は保証しない。
- 候補は既存の4項目テンプレートを使い、根拠・依存・優先度・重複候補・保留理由を記録する。調査未完了を「重複なし」と扱わない。
- バッチ成果物は `worklog/batches/YYYYMMDD-{topic}/tasks.md`、`approval.md`、`worklog.txt` を基本とし、命名衝突を避ける。
- 承認判断はタスクIDと改訂版に結び付け、承認履歴とIssue処理状態を分ける。部分承認を許容し、依存先が未承認・保留の後続候補は原則起票を保留する。
- 「Issue化して承認」「案のみ承認」「保留」「却下」「修正要求」「既存Issue再利用」を区別する。Issue作成承認は新Issueの実装承認を意味しない。
- 起票直前にIssueを再検索する。起票結果不明や識別子検索0件で即再発行せず、照合待ちとして扱う。作成済みIssueはBatch ID・Task IDで追跡し、成功済み候補を再作成しない。
- Issue作成後はGitHub Issueを正本、ローカル `task.md` を写しとする。承認、GitHub操作確認、Git運用の正本と矛盾させない。
- Worktree並列実装、Docker実行制御、独立progressファイル、専用管理スクリプトは今回の対象外。
- 文書とSkillの変更に限定し、既存の未コミット・未追跡作業を保全する。最新mainおよびIssue #26の状態を確認し、競合する変更を上書きしない。

## Done When

- [x] `create-task` が単一タスク経路と複数候補のバッチ経路を区別し、後者で既存Skillを再利用した並行調査・候補統合・一括承認手順を持つ。
- [x] `tasks.md` と `approval.md` の書式、Task ID・改訂、系統別調査状態、承認履歴、Issue処理状態、再開情報が定義されている。
- [x] 部分承認、保留・却下、候補改訂後の再承認、依存先未承認、調査不完了の扱いが明確である。
- [x] 承認済み候補のみIssue化し、直前の重複検索、Batch/Task識別、部分失敗・結果不明・中断後の照合と再開を定義している。
- [x] Issue作成と実装承認の分離、#26のGitHub操作確認、承認・Git・worklogの各正本との参照関係が整合している。
- [x] 少数候補のドライランまたはモックで、重複統合、部分承認、改訂再承認、部分調査、起票後中断時の重複防止を確認する。実Issueを作成する検証は本Issueで承認された候補に限る。
- [x] 独立レビューと指摘対応を行い、変更と検証結果を報告する。承認範囲でブランチ、commit、push、PR作成と自己レビューを行い、マージは人間に委ねる。
