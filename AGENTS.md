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
- リポジトリ内のファイル編集はプロジェクトディレクトリで行う。すべてのGit・GitHub CLI操作（読み取りを含む）は `docker/dev-tools/run.sh` 経由で `miohiki-dev-tools:1` コンテナ内から実行し、ホストの `git` / `gh` を使わない。Python等の開発環境・依存関係と開発用ソースコードのビルド・実行・テストも、WSL2経由でDocker Engineを使ったコンテナ内で行う。Docker/WSLまたは開発ツールイメージが使えない場合、Git/GitHub操作やそれらコンテナを必要とする作業は停止し、独立した調査・編集を続けて未実施事項を報告する。
- `.agents/`・`.codex/` 配下を含む、Codex/Agentの指示・Plugin・Skill・Marketplace・プロジェクト設定などホスト上で適用される設定は、ホスト上で編集・設定・確認まで完結させる。YAML・JSON・TOML等の構文・スキーマ確認も、ホスト設定の一部としてホスト上で行い、Dockerコンテナを起動しない。これらの確認のための開発ツール導入も行わず、利用可能なホスト標準機能や既存ツールを使う。ホストOSへの開発ツール導入やシステム設定変更が必要な場合は、プロジェクト内変更と区別し、承認条件は `.codex/guidelines/approval.md` に従う。
- Windows上のCodexは、PowerShellのサンドボックス外承認付き実行経路（`require_escalated`）から `wsl --exec bash <WSL上のrepoパス>/docker/dev-tools/run.sh <git|gh> ...` としてツールを起動する。通常のサンドボックス内から `wsl` を起動しない。`Wsl/E_ACCESSDENIED` が出た場合はWSL停止と決めつけず、同じ操作を承認済み経路で確認する。WSL UbuntuではDocker Engineとrunnerを起動し、Git/GitHub CLI本体は開発ツールイメージ内で実行する。
- repo-local Marketplace は `.agents/plugins/marketplace.json`、プロジェクト内有効化は `.codex/config.toml` で管理する。スキルは原則としてサードパーティ製Pluginを利用する。導入PluginのSkillsは既存の承認・Git・テスト・Docker方針を上書きしない。Superpowersは必要な補助手順だけ利用し、Research Agent Skillsの多数の同梱Skillも要求に合うものだけ個別に選ぶ。選んだSkillのライセンス、依存、ネットワーク、ファイル変更を確認してから使う。Plugin導入はそれらの操作を包括承認しない。
- 会話やドキュメントは、特段の指定がなければ日本語で記述する。
- Git・GitHub 操作は `.codex/guidelines/git-workflow.md` の共通ルールに従う。
- 権限・認証・環境等で操作が失敗した場合は、停止箇所と状況に合う手動 CLI・確認方法・再開点を案内する。詳細は Git ワークフローを参照する。

承認と停止条件の正本は `.codex/guidelines/approval.md` とする。

## タスク

- 原則として GitHub Issue を起点に作業する。タスクは Goal、Context Pointers、Constraints、Done When の4項目で構成する。
- Issue を起点に調査・設計・実装・検証を行い、検証結果に基づき Done When で完了を判定する。未決事項に直接依存しない作業は承認範囲内で継続する。
- 全体構成は参照資料とし、Issue やユーザーの指示で明示された範囲を超えて今回の作業対象に含めない。新しい論点が出た場合は、どの Done When の達成を妨げるかを示し、範囲内の作業を続ける。
- 承認済みの範囲内にある実装・テスト・自己レビューは再承認なしで進める。Done When の変更や破壊的操作が必要な場合は、影響する作業を止めてユーザーの判断を求める。その他の承認・停止条件は `.codex/guidelines/approval.md` に従う。
- 作業中に判明した未解決事項や、現タスク中に対応が難しい課題は、既存 Issue との重複を確認した上で別 Issue として起票し、元 Issue・PR・最終報告にリンクを記載する。事実・未検証事項、対応が難しい理由、依存関係、元タスクへの影響と再開条件を記録する。元 Issue の目的・完了条件を無断で広げたり、達成を妨げる未解決事項を別 Issue 化しただけで完了扱いしたりしない。Issue 作成時は `.codex/guidelines/git-workflow.md` の独立確認に従い、新 Issue の実装は承認後に行う。
- 各タスクは承認範囲でPRを作成し、本文に確認済み・未確認・別 Issue 候補を分けて記載する。自己レビュー後にユーザーへレビューを依頼する。重大問題があり通常PRを出せない場合、安全ならドラフトPRを作成し、安全でない場合は理由と再開条件を記録する。PRの最終レビュー・マージは人間が行い、AIはマージしない。
- Issue はタスク定義の正本とする。報告と引継ぎは `.codex/guidelines/worklog-policy.md` を参照する。

## 要件・設計の検討

- 合意済み、提案、未決定を区別し、正本と成果物の保存・引継ぎは `.codex/guidelines/worklog-policy.md` に従う。
- 複数の専門家による要件整理・議論・設計には、利用可能な専門 Agent と適切なサードパーティ製スキルを用いる。
- 承認済みの要件・設計と議論記録の扱いは `.codex/guidelines/multi-agent-workflow.md` を参照する。

## 報告書

- 報告は原則として会話内で行う。ユーザーから保存先の指定がある場合に限り、その場所へ成果物を保存する。
- `docs/` は承認済みの要件・設計・判断、`data/output/` は実験の生データ・生成物とする。報告を確定仕様として扱わない。
