# 外部Software-Engineering-Skills Pluginをプロジェクト管理対象から外す

Issue: https://github.com/n-jun-k2/miohiki/issues/50

取得・同期日時: 2026-12-10 13:06 JST

## Goal

リポジトリ内にコピー・有効化した外部Software-Engineering-Skills Pluginをプロジェクトの保守対象から外す。`plugins/software-engineering-skills/`とプロジェクト専用の登録・有効化・参照を整理し、外部PluginのコピーやMarketplaceを個別に管理しなくても、既存のプロジェクト内要件整理フローを使える状態にする。

## Context Pointers

- [Issue #38](https://github.com/n-jun-k2/miohiki/issues/38)：Plugin導入経緯・現行の未達事項。
- [Issue #40](https://github.com/n-jun-k2/miohiki/issues/40)：プロジェクト限定Marketplace認識の調査。Pluginの追加・削除は対象外として完了。
- `plugins/software-engineering-skills/`：外部からコピー・日本語化した2つのSkillとmanifest、ライセンス、由来記録。
- `.agents/plugins/marketplace.json`、`.codex/config.toml`：プロジェクト専用Plugin登録と有効化。
- `.agents/skills/flow-requirements/SKILL.md`、`README.md`：Plugin Skillの参照箇所。
- `docs/requirements/`：プロジェクト内の要件書テンプレート・要件資料。Plugin廃止後も維持する。

## Constraints

- 対象はSoftware-Engineering-Skillsのプロジェクト内コピーと、その有効化・参照だけ。Superpowers等、他Pluginは変更しない。
- Plugin依存を除去し、既存のプロジェクト内要件整理フローから外部Skill名への参照をなくす。要件整理・要件定義書作成の既存機能に必要な内容は、現行プロジェクト内フローと資料を確認してから整理する。
- `docs/requirements/`のテンプレート・既存要件資料および過去のIssue/作業記録は削除しない。歴史記録に残るPlugin導入経緯は現状記録として扱う。
- ユーザー領域・グローバル設定・Pluginキャッシュは変更しない。
- `.agents/`・`.codex/`などホスト設定はホスト上で編集・確認し、JSON/TOMLの検証にDockerを使わない。
- Issue #38の未達条件・完了状態との整合を確認する。最終レビューとマージは人間が行う。

## Done When

- [x] 現在のPlugin配置と有効な参照を一覧化し、削除・更新対象と保持対象を記録する。
- [x] `plugins/software-engineering-skills/`とそのローカルMarketplace登録・`.codex/config.toml`有効化設定を除去する。
- [x] `flow-requirements`とREADMEから現行運用に不要なPlugin依存・利用説明を整理し、プロジェクト内での要件整理フローが成立する。
- [x] 有効設定・Skill・READMEにSoftware-Engineering-Skills Pluginへの参照が残っていないことを確認する。過去のworklogは除外する。
- [ ] 要件定義テンプレート・既存要件資料と他Pluginの設定が保持され、ホスト上のJSON/TOML等の設定確認が通る。
- [x] 変更を自己レビューし、結果とIssue #38/#40との関係を記録してDraft PRを作成する。マージは人間に委ねる。
