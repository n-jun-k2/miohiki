# 調査結果

Issue #34 の対象ブランチ `docs/34-agent-log-retirement`（base: `origin/main` / `14e1607`）で調査。Issue #32 / PR #33 のマージ内容は base に含まれる。

## 現状

- `agent_log/` には Markdown 15 ファイルがある。内容は現行運用ルール、現在の要件索引、承認済み計画・設計、提案、旧い技術調査、索引に分かれている。
- `.codex/guidelines/` は承認・Git・作業ログ・コーディング規約の現行正本を持つ。今回、単体テストと Agent 運用方針を同じ場所へ集約し、`AGENTS.md`、README、Skills の参照を切り替えた。
- `agent_log/` へのパス参照は、初回棚卸し時点で 43 ファイル・92 行。`AGENTS.md`、README、`.agents/skills/`、`.codex/`、`docs/`、discussion/task worklog の旧記録を含む。
- `docs/plans/rdma-pull-poc.md` は重複した旧計画の内容をほぼ含む。`docs/architecture/rdma-pull-poc.md` は重複した旧設計と同等であり、旧版にある正本・状態案内は現行 `docs/research/rdma-poc-outcome.md` に統合できる。
- `worklog/reports/20261128_rdma-pull-poc-progress.md` は詳細な試験バージョンと失敗条件を含むため、短い `docs/research/rdma-poc-outcome.md` だけでは代替できない。作業記録として保存する。
- 技術レビューは pyverbs 第一候補の方針承認を記録する一方、同じ discussion conclusion は提案・未承認と記していた。2026-11-28 のユーザー承認記録を確認し、方針承認済み・PoC未検証、後続で RDMA 実装保留という時系列に移管先を統一した。
- `docs/requirements/mot-project-overview.md` は初期 MOT 候補と後続合意・未決を同じファイルに含む。状態の区別を保って移管した。
- ルート checkout `D:\miohiki` には、今回の作業と無関係な変更・未追跡ファイルがある。変更せず専用 worktree を使用している。

## 配置方針案

| 現在のファイル | 処置・移管先 | 理由 |
|---|---|---|
| `README.md` | 削除。索引機能を `README.md` と `.codex/guidelines/README.md` に分担 | 役割混在の索引をなくし、利用者向け案内と Agent 運用規則の入口を明確化 |
| `unit-test-policy.md` | `.codex/guidelines/unit-test-policy.md` | 全サービスで使う現行規則 |
| `development-agent-policy.md` | `.codex/guidelines/development-agent-policy.md` | 承認済みの現行 Agent 実施方針 |
| `multi-agent-workflow.md` | `.codex/guidelines/multi-agent-workflow.md` | Agent/Skill の利用・成果物・検証運用 |
| `requirements.md` | `docs/requirements/mot-project-overview.md` | 現行合意・未決・未承認候補を区別する要件索引 |
| `tam-proposal.md` | `worklog/discussions/20261125-182408-mot-requirements/tam-proposal.md` | 承認済み要件に至る未承認の提案・経緯 |
| `zenoh-migration-plan.md` | `docs/plans/zenoh-container-data-sharing.md` | 承認済みの計画。PoC結果と区別し、計画時点の状態を保つ |
| `zenoh-profiling-selection.md` | `worklog/reports/20261128_zenoh-profiling-selection.md` | 未承認・未実施の計測案 |
| `rdma-python-technology-review.md` | `docs/research/rdma-python-technology-review.md` | 承認済み技術候補の記録。後続で保留・未実施となった状態を併記 |
| `rdma-pull-poc-progress.md` | `worklog/reports/20261128_rdma-pull-poc-progress.md` | 詳細な環境別調査・失敗記録を保持 |
| `rdma-pull-poc-plan.md` | `docs/plans/rdma-pull-poc.md` へ統合後、重複コピーを削除 | 既存の承認済み正本を優先し、唯一の版にする |
| `rdma-pull-poc-design.md` | `docs/architecture/rdma-pull-poc.md` へ統合後、重複コピーを削除 | 既存の承認済み設計正本を優先し、唯一の版にする |
| `development-workflow-proposal.md` | `worklog/reports/20261126_development-workflow-proposal.md` | 構築経緯の履歴。現在の手順はガイドラインと Skills が正本 |
| `git-workflow-proposal.md` | `worklog/reports/20261126_git-workflow-proposal.md` | 構築経緯の履歴。現在の手順は Git ガイドラインが正本 |
| `reporting-workflow-proposal.md` | `worklog/reports/20261126_reporting-workflow-proposal.md` | 構築経緯の履歴。現在の報告手順は worklog policy と Skill が正本 |

## 未決・確認事項

- Agent 運用の規範文書をどの程度に分けるかは、移管先の既存内容と重複を比較した上で最小数に整理する。
- 過去の議論・会話をそのまま保存した `.txt` ログに含まれる旧パス表記は史料として保持し、現行リンクには使用しない。
- Git の rename 判定に頼らず、削除する重複文書の固有情報が canonical docs / worklog に残ることを差分で確認する。

## 実施後の確認

- Markdown のリンク先をローカルパスとして走査し、壊れたリンク 0 件を確認した。
- 現行 Markdown の有効なリンク・設定参照から旧ディレクトリへの参照を除去した。過去の会話・議論をそのまま記録した `.txt` 内の旧パス表記は、歴史的な引用として保全し、現行リンクには使用していない。
