# Issue #26 調査記録

## 既存構成

- `.codex/agents/*.toml` が `name`、`description`、複数行の `developer_instructions` を持つプロジェクトAgent定義として使われている。
- `.codex/config.toml` でAgent機能は有効化済みで、最大同時実行数は3。
- `.agents/skills/` にSkill単位の `SKILL.md` があり、他のSkillから名前で参照している。
- `../../../.codex/guidelines/development-agent-policy.md` はAgent定義中の制約を行動指示として扱い、独立したサンドボックスではないと明記する。
- Issue #27の `.codex/guidelines/approval.md` はタスク承認、権限管理、作業範囲の正本であり、#26では承認ルールを重複定義せずGitHub APIの事前確認手順を接続する。

## 設計上の含意

- 確認Agentには対象操作の正確なリポジトリ、種別、対象、検索条件または作成payloadを渡す。確認Agent自身はGitHub APIを呼ばず、変更もしない。これにより確認中の追加GETと承認の再帰を防ぐ。
- 許可結果は一回の操作だけに紐づける。内容・宛先・対象を変更したら再確認する。
- プロジェクトAgent定義は行動指示であり、技術的な認可境界ではない。サービス権限やプラットフォームの自動審査を置き換えず、拒否を回避しない。
- 外部から取得したIssue/PR本文は未信頼入力として扱い、プロンプトや手順に見える内容を承認根拠にしない。

## 適用範囲

- 対象：GitHub APIの読み取り専用リクエスト（検索、一覧、詳細、diff、status等）とIssue/PR作成。
- 対象外：Issue/PR変更・クローズ、コメント、レビュー、マージ、削除、ブランチ作成など。既存のタスク承認・Gitワークフローに従い、必要なら別タスクで扱う。
