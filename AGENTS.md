# AGENTS.md

## プロジェクト概要

このリポジトリは、複数の Detection 結果や SOT を基に、依存関係をなるべく減らした MOT を目指すプロジェクトです。概要は `README.md` を参照してください。

## 作業方針

- 変更前に既存の実装とドキュメントを確認し、プロジェクトの目的に沿って変更する。
- 新しい依存関係は必要性を検討し、可能な限り少なく保つ。
- 既存の変更を尊重し、依頼に関係のない変更を避ける。
- 実装や設定を追加・変更した場合は、利用方法や必要な環境について `README.md` を適宜更新する。
- 変更に適したテストや動作確認を実施し、実施できなかった場合はその旨を報告する。
- 単体テストは `.codex/guidelines/unit-test-policy.md` の pytest・ケース定義・各サービスでの実行方針に従う。
- コードの設計・計画・実装・テスト・レビュー前に `.codex/guidelines/coding-standards.md` を読み、適用する。
- リポジトリ内の編集とGit操作はプロジェクトディレクトリで行う。Python等の開発環境・依存関係と開発用ソースコードのビルド・実行・テストは、WSL2経由でDocker Engineを使ったコンテナ内で行う。Docker/WSLが使えない場合は、それらコンテナを必要とする開発作業だけを止め、独立した調査・編集・Git操作を続ける。
- `.agents/`・`.codex/` 配下を含む、Codex/Agentの指示・Plugin・Skill・Marketplace・プロジェクト設定などホスト上で適用される設定は、ホスト上で編集・設定・確認まで完結させる。YAML・JSON・TOML等の構文・スキーマ確認も、ホスト設定の一部としてホスト上で行い、Dockerコンテナを起動しない。これらの確認のための開発ツール導入も行わず、利用可能なホスト標準機能や既存ツールを使う。ホストOSへの開発ツール導入やシステム設定変更が必要な場合は、プロジェクト内変更と区別し、承認条件は `.codex/guidelines/approval.md` に従う。
- Windows上のCodexからWSL/Docker Engineを使う操作は、PowerShellのサンドボックス外承認付き実行経路（`require_escalated`）から `wsl --exec docker ...` として実行する。通常のサンドボックス内から `wsl` を起動しない。`Wsl/E_ACCESSDENIED` が出た場合はWSL停止と決めつけず、同じ操作を承認済み経路で確認する。WSL UbuntuはDocker CLI/Engine操作に限って使用する。
- repo-local Marketplace は `.agents/plugins/marketplace.json`、プロジェクト内有効化は `.codex/config.toml` で管理する。導入PluginのSkillsは既存の承認・Git・worklog・テスト・Docker方針を上書きしない。Superpowersは必要な補助手順だけ利用し、Research Agent Skillsの多数の同梱Skillも要求に合うものだけ個別に選ぶ。選んだSkillのライセンス、依存、ネットワーク、ファイル変更を確認してから使う。Plugin導入はそれらの操作を包括承認しない。
- 会話やドキュメントは、特段の指定がなければ日本語で記述する。
- Git・GitHub 操作は `.codex/guidelines/git-workflow.md` の共通ルールに従う。
- 権限・認証・環境等で操作が失敗した場合は、停止箇所と状況に合う手動 CLI・確認方法・再開点を案内する。詳細は Git ワークフローを参照する。

承認と停止条件の正本は `.codex/guidelines/approval.md` とする。

## タスクと作業ログ

- 原則として GitHub Issue を起点に作業する。単一タスクの定義・Issue 作成は `create-task`、複数タスク候補の洗い出し・一括承認・Issue化は `flow-task-batch` を使用し、いずれも Goal、Context Pointers、Constraints、Done When の4項目で構成する。
- Issue を入力として `flow-development` を実行し、検証結果に基づき Done When で完了を判定する。未決事項に直接依存しない作業は承認範囲内で継続する。
- 作業中に現在のIssueの範囲外の課題が判明した場合、元Issueの目的・完了条件を無断で広げず、create-task で重複を確認して別Issue案にする。Issue作成が現在の承認範囲または継続中の明示的なユーザー指示に含まれる場合は起票し、それ以外は案と依存関係を記録して承認を得る。依存・関連と元タスクへの影響を記録し、新Issueの実装はそのIssueへの承認後に行う。
- 各タスクは承認範囲でPRを作成し、自己レビュー後にユーザーへレビューを依頼する。重大問題があり通常PRを出せない場合、安全ならドラフトPRを作成し、安全でない場合は理由と再開条件を記録する。PRの最終レビュー・マージは人間が行い、AIはマージしない。
- Issue はタスク定義の正本とし、作業記録はタスク単位で管理する。記録・例外・保存先は `.codex/guidelines/worklog-policy.md` を参照する。

## 要件・設計の検討

- 合意済み、提案、未決定を区別し、正本と成果物の保存・引継ぎは `.codex/guidelines/worklog-policy.md` に従う。
- 複数の専門家による要件整理・議論・設計には、それぞれ `flow-requirements`、`flow-discussion`、`flow-design` を利用する。手順は各 Skill とその参照先に従う。
- 承認済みの要件・設計と議論記録の扱いは `.codex/guidelines/multi-agent-workflow.md` を参照する。

## 報告書

- タスク固有の報告は `wf-report` を使いタスクの `report.md` に保存する。複数タスクや Issue に属さない簡易報告は `worklog/reports/` に保存する。詳細は `.codex/guidelines/worklog-policy.md` を参照する。
- `docs/` は承認済みの要件・設計・判断、`data/output/` は実験の生データ・生成物とする。報告を確定仕様として扱わない。
