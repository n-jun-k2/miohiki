# Issue #50 作業報告

## 変更

- `plugins/software-engineering-skills/` を削除。
- Marketplaceから当該ローカルPlugin登録を削除し、SuperpowersとResearch Agent Skillsは保持。
- `.codex/config.toml` から当該Pluginの有効化だけを削除し、他Plugin設定を保持。
- `flow-requirements` をプロジェクト内資料・実装確認、既存要件テンプレート、専門Agentレビューで完結する説明に更新。
- 構成・通信・処理順が論点の場合にMermaid図を作成し、要件文と図の整合を確認する手順を追加。
- READMEのPlugin一覧と要件整理案内を現状に合わせて更新。

## Issue #38 / #40 との関係

- #38はPlugin導入の履歴として保持する。過去の作業が当時完了していた事実や、アプリ上のSkillロード未確認という記録は遡及変更しない。
- #50はPluginコピーの保守終了を扱う。#38の未達だったアプリ確認はPluginを外すことで不要になるが、#38自体の状態やGitHub上のIssue/PRはこの変更では更新していない。
- #40はMarketplace認識調査の履歴として保持する。外部Pluginの削除やユーザー/グローバル設定変更は行わない。

## 確認

- PowerShell `ConvertFrom-Json` でMarketplace JSONを読み込み、登録が `superpowers` と `research-agent-skills` のみであることを確認。
- Plugin名、外部Skill名、ローカルPlugin pathの参照を `.agents/`、`.codex/`、README、AGENTS、docsから検索し、該当なしを確認。汎用Marketplace名は維持。
- Pluginコピーの削除先を絶対パスで確認し、worktree内の `plugins/software-engineering-skills/` のみ削除。
- `docs/requirements/` と既存要件資料は変更していない。
- `git -c core.whitespace=cr-at-eol diff --check` は成功。
- TOML parser検証は未実施。WindowsのPython aliasは起動拒否され、PowerShellに `ConvertFrom-Toml` はなく、既存Node環境にもTOML moduleは見つからなかった。開発ツールは追加していない。
- pytest等のテストは実行していない（文書・ホスト設定変更のみ）。

## 残作業

- TOML parserによる検証は利用可能な既存ホストツールがなく未実施。
- Draft PR [#52](https://github.com/n-jun-k2/miohiki/pull/52) を作成。TOML検証Done Whenは未達のためIssue #50はcloseせず、PRは `Refs #50` とした。
- GitHub上の差分・本文・CI状態の作成後確認を実施し、結果を追記する。mainへの直接push/mergeは禁止のため、最終マージは人間に委ねる。
