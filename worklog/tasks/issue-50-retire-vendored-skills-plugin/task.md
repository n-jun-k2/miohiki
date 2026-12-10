# Software-Engineering-Skills のローカルコピーをGit管理対象外にする

Issue: https://github.com/n-jun-k2/miohiki/issues/50

## Goal

Software-Engineering-Skills Pluginは引き続き利用し、リポジトリ内の `plugins/software-engineering-skills/` コピーだけをGit管理対象から外す。

## Context Pointers

- `.agents/plugins/marketplace.json` と `.codex/config.toml`：Pluginの登録・有効化。
- `.agents/skills/flow-requirements/SKILL.md` と `README.md`：Plugin利用の説明。
- `plugins/software-engineering-skills/`：リポジトリ内のローカルコピー。

## Constraints

- Pluginの登録、有効化、利用説明を維持する。
- Git管理対象から外す範囲は `plugins/software-engineering-skills/` のみ。
- 他Plugin、ユーザー領域、グローバル設定、Pluginキャッシュは変更しない。
- 最終レビューとマージは人間が行う。

## Done When

- [x] ローカルコピーを `.gitignore` で除外する。
- [x] Pluginの登録・有効化・利用説明を維持する。
- [x] ローカルコピーが作業ツリーにあり、Gitの追跡対象外であることを確認する。
- [ ] PR #52 の差分と説明をこの目的に合わせて更新する。
