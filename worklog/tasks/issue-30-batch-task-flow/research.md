# 調査記録

## 現行定義

- `.agents/skills/create-task/SKILL.md` は、自然文から単一の4項目タスクを定義し、既存Issue検索・作成、ローカル写し、実行依頼の有無を扱う。GitHub読み取り/作成前に `wf-github-operation-approval` を通す。
- `.agents/skills/create-task/task-template.md` は Goal、Context Pointers、Constraints、Done When を定義する唯一のタスクテンプレート。
- `.agents/skills/wf-github-operation-approval/SKILL.md` は各GitHub読み取りまたはIssue/PR作成に対する、別Agentの一回限りALLOWを求める。検索0件を作成許可とみなさず、内容変更・再試行にも許可を流用しない。
- `.codex/guidelines/approval.md` はタスク実行承認と停止条件の正本。Issue作成とそのIssueの実装は別承認。
- `.codex/guidelines/worklog-policy.md` は Issue taskディレクトリと `task.md`、`research.md`、`plan.md`、`findings.md`、`report.md`、`worklog.txt` の役割、再開時のGitHub/Git照合を定義する。

## 関連Issue

- #9 はAgent/Skill間の成果物管理、並列作業、再開を定義済み。
- #10 はタスク単位の承認範囲と停止条件を整理済み。
- #21 は範囲外課題の個別Issue化、重複検索、Issue作成承認と実装承認の分離を反映済み。
- #26 はIssue/PRの検索・作成前に独立確認を求める。PR #29の実装は最新mainに含まれるがIssueはOpen。ここでは既存Skillを参照し、独自の確認規則を再定義しない。
- #27 は承認正本を `.codex/guidelines/approval.md` に移行済み。

## 設計との差分

既存Skillは単一タスクの起票には対応するが、複数候補を並行調査し、候補間の重複・依存を整理し、部分承認・部分起票・中断後再開を管理するインターフェースがない。設計記録は `worklog/discussions/20261202-1050-create-task-batch/` に保存した。

## 実装判断

独立した上位フローを `.agents/skills/flow-task-batch/SKILL.md` に定義し、`create-task` を入口として複数候補依頼だけそこへ案内する。タスクの4項目定義とIssue個別化は `create-task` の規則を参照する。新規Agentや実装コードは追加しない。
