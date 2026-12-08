# Software-Engineering-Skills Pluginをプロジェクト限定で導入する

Issue: #38
URL: https://github.com/n-jun-k2/miohiki/issues/38
同期日時: 2026-12-07 21:36:04 JST

## Goal

MITライセンスで公開されている Software-Engineering-Skills Plugin を本プロジェクト限定で導入し、現行要件の整理から、機能要件・非機能要件を含む要件定義書と検証可能な受け入れ条件・追跡表を作成できる流れを整える。

## Context Pointers

- [Issue #32](https://github.com/n-jun-k2/miohiki/issues/32)：外部 Plugin 活用に向けた既存 Skills・Agents と開発フローの調査・移行計画。導入時の重複・競合確認と依存関係の根拠。
- `.agents/skills/flow-requirements/SKILL.md`：現行のヒアリング・専門レビューによる要件整理フロー。
- `.agents/skills/create-task/SKILL.md`：要件から Issue を作成する既存フロー。
- `.codex/guidelines/approval-policy.md`、`.codex/guidelines/worklog-policy.md`：承認範囲と成果物の保存規則。
- [Software-Engineering-Skills](https://github.com/kabiir90/Software-Engineering-Skills)：候補 Plugin。MIT ライセンス、Codex Plugin Manifest と `project-discovery` / `requirements-engineering` スキルを含む。
- [候補 Plugin のライセンス](https://github.com/kabiir90/Software-Engineering-Skills/blob/main/LICENSE)、[Plugin Manifest](https://raw.githubusercontent.com/kabiir90/Software-Engineering-Skills/main/.codex-plugin/plugin.json)：ライセンスと公開内容の確認先。

## Constraints

- 導入先はこのリポジトリだけとする。ユーザー領域・グローバル設定を変更しない。プロジェクト単位の導入ができない場合は、その制約と代案を記録して停止する。
- 実際に導入する時点のソース、タグ/コミット、ライセンス、Codex 対応、導入方法を確認し、再現可能なバージョンを固定する。MIT の著作権・ライセンス表示を保つ。
- 現行 Skills、AGENTS.md、ガイドラインを上書き・削除しない。インストーラーや Plugin が追加する規則を確認し、重複・矛盾する場合は導入方法を調整して差分をレビュー可能にする。
- 既存の `flow-requirements` によるヒアリング・専門レビューを活かし、候補 Skill の責務との境界、起動条件、成果物への受け渡しを明確にする。
- 機能要件、測定方法を伴う非機能要件、業務ルール、例外、未決事項、受け入れ条件、要件とテストの追跡可能性を成果物に含める。確認されていない要件や数値を捏造しない。
- Issue #32 の調査・移行計画と矛盾しないよう依存関係を確認する。Issue 作成は導入作業の追加承認を意味しない。
- 最終レビューとマージは人間が行う。

## Done When

- [x] 対象バージョンのライセンス、Plugin/Skill の内容、導入手段、プロジェクト限定の適用範囲を確認・記録する。
- [x] 既存 Skills、AGENTS.md、ガイドラインとの重複・競合を比較し、導入対象と責務分担を記録する。
- [x] Software-Engineering-Skills Plugin をプロジェクト限定で導入し、バージョンとライセンス表示を確認できる。
- [x] 現行 `flow-requirements` と導入 Skill をつなぎ、要件定義書の作成・レビュー・未決事項の扱いが分かる。
- [x] 要件定義書のテンプレートまたは規定に、機能要件・非機能要件・根拠/状態・受け入れ条件・追跡情報を含める。
- [x] サンプルの要件入力を使い、ヒアリングから要件定義書までの流れを試し、推測で未決事項を埋めないことを確認する。
- [ ] 導入した Skill がこのプロジェクトで利用可能で、他プロジェクトやグローバル設定に影響しないことを確認する。
- [x] 導入内容、検証結果、未解決事項をタスク記録と PR にまとめる。

注: Plugin のrepo-local登録と有効化設定まで実施。アプリ上のMarketplace表示とSkillロードは未確認のため7項目目は未達。
