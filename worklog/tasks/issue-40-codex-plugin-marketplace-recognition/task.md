# Codex のプロジェクト限定 Plugin Marketplace 認識を調査する

Issue: #40
URL: https://github.com/n-jun-k2/miohiki/issues/40
同期日時: 2026-12-08 11:06 JST

## Goal

Codex がリポジトリ内の Marketplace 設定（`.agents/plugins/marketplace.json`）と Plugin 有効化設定（`.codex/config.toml`）をプロジェクト限定で認識できるか、対応条件と実際の挙動を調査し、Issue #38 の未達条件をどう扱うか判断できる根拠をまとめる。

## Context Pointers

- [Issue #38](https://github.com/n-jun-k2/miohiki/issues/38)：Software-Engineering-Skills Plugin 導入。本調査で未確認になったプロジェクト限定の読み込み・利用確認。
- `.agents/plugins/marketplace.json`：プロジェクト内 Marketplace 定義。
- `.codex/config.toml`：プロジェクト内 Plugin 有効化設定。
- `plugins/software-engineering-skills/.codex-plugin/plugin.json`：ローカル Plugin Manifest。
- WSL 2 から確認した `codex.exe` は WindowsApps 配下の Windows 実行ファイル（CLI 0.171.0-alpha.13.2）。`codex plugin list --marketplace miohiki-local --json` は `installed` / `available` ともに空配列だった。以前の `codex plugin list --json` は15秒でタイムアウトした。
- [OpenAI公式 Plugin ドキュメント](https://developers.openai.com/plugins/build/plugins)：repo Marketplace の配置・有効化とプロジェクト信頼条件の確認。

## Constraints

- 本タスクは対応方法の調査・再現確認・推奨案の記録までとし、Plugin の追加・削除・グローバル設定変更、Marketplace 登録、Issue #38 の要件変更は行わない。
- プロジェクト限定の適用範囲を維持し、ユーザー領域や他プロジェクトへ影響する操作を行わない。
- Windows 版 Codex と WSL 2 上の実行経路を区別し、実行した CLI、起動元、作業ディレクトリ、バージョン、結果を記録する。WSL から Windows 実行ファイルを呼ぶ経路を Linux 版として扱わない。
- 確認できた事実、再現できていない点、推測、製品仕様の根拠を分けて記載する。
- 設定変更や導入方式変更が必要と判明した場合は、影響と選択肢を提示して停止し、実施は別途承認を得る。
- Issue #38 との依存・影響を記録する。PR の最終レビュー・マージは人間が行う。

## Done When

- [x] 対象 Codex のバージョンと Plugin/Marketplace のプロジェクト設定対応範囲を、信頼できる仕様または実機確認で明らかにする。
- [x] 現在のプロジェクト設定を用いた確認手順を記録し、Marketplace 定義・Plugin Manifest・有効化設定がどこまで認識されるかを確認する。未確認の app path と trust 状態は未確定として記録した。
- [x] Windows Codex と WSL 2 上の実行経路を区別して結果を記録する。WSL 2 に Linux 版 Codex がある場合は、その実体とバージョンも確認する。Linux native CLI は PATH と一般的な場所では見つからなかったと範囲を限定した。
- [x] プロジェクト限定を保てる対応方法、または対応できない場合の代案と影響を比較する。グローバル設定への登録を必要とする案はその旨を明記し、実行しない。
- [x] Issue #38 のどの Done When が達成・未達か、次に必要な判断や作業とともに整理する。
- [x] 調査結果、根拠、未解決点、再開手順をタスク記録にまとめる。
