# Issue #27 実施報告

## 結果

承認フローの正本を `.codex/guidelines/approval.md` に移し、開発・調査・計画・実装・検証・報告の現行手順を参照先へ更新した。旧 `approval-policy.md` は互換案内とし、過去の記録からのリンクを維持した。

環境ルールを対象別に整理した。リポジトリ内の編集とGit操作、Dockerを必要とするビルド・実行・依存解決・コンテナ検証、ホストOS設定・ツール導入・権限変更・共有データ変更を別条件とした。Docker/WSLが使えない場合はコンテナ依存作業だけを保留し、独立した編集・調査・Git操作を続ける。

## 原因分析

従来のAGENTS.mdとSkillが、プロジェクト内ファイル編集、Dockerコンテナ内の実行・検証、ホストOSの変更を一括してDocker必須と定めていた。そのため、Gitブランチ作成や文書編集までWSL/Dockerが必要と誤認し、WSLアクセス拒否をタスク全体の停止理由にしていた。今回、作業環境をコマンドの実行場所ではなく、タスクの対象と操作内容から判断するルールに変更した。

## 変更した主なファイル

- `.codex/guidelines/approval.md`：正本と環境影響の分類を定義。
- `.codex/guidelines/approval-policy.md`：互換案内に変更。
- `AGENTS.md`、`.agents/skills/`、`.codex/guidelines/`、`agent_log/`：現行参照と環境手順を更新。
- `agent_log/unit-test-policy.md`：コンテナ依存テストと独立した文書・設定確認を区別。

## 検証・レビュー

- `git -c core.whitespace=cr-at-eol diff --check`：成功。
- 現行ガイドライン・Skillの旧パス参照を検索し、残存なし。履歴資料の参照先は互換案内で維持。
- 文書変更のみのため、自動テストは追加・実行していない。
- 独立レビュー：初回の時刻記録Warningを修正後、Critical・Warning・追加指摘なし。

## GitHub

- Issue: https://github.com/n-jun-k2/miohiki/issues/27
- Branch: `docs/27-approval-flow`
- Base: `main` at `1bc7325`
- PR: https://github.com/n-jun-k2/miohiki/pull/28
- Commit: `a190297501174f9081f75712dc204567e81214ac`
- GitHub上の自己レビュー：base `main`、head `docs/27-approval-flow`、22ファイルの差分を確認。PRはopen・mergeable。
- CI：実装コミット `a190297` のGitHub Actions `PR diff check` が成功（run `46781712258`、job `diff-check`）。
- 残作業：人間によるレビューとマージ。
