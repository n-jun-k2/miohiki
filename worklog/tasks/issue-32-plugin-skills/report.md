# Issue #32 進捗報告

## 結果

既存16 Skills、8 Agentsと外部候補4件を調査。Issue/承認・GitHub操作ゲート・worklog・テスト・MOT固有役割を外部総合フローで置換しない方針とした。

ユーザー指示に基づき、次の2 Pluginをrepo-local Marketplaceへ登録し、`.codex/config.toml`でプロジェクト内有効化した。

- Superpowers v7.0.2 (`obra/superpowers`)
- Research Agent Skills v1.2.0 (`KalarisLabs/research-agent-skills`、manifest上283 Skills)

両方のMarketplace installation policyは`INSTALLED_BY_DEFAULT`。`citation-verification`の単独コピーはPlugin同梱版との二重ロードを避けるため削除。AGENTS.mdとREADMEに優先ルール、Research Skillsの個別選択、ネットワーク・書込み権限を自動承認しないこと、プロジェクト有効化の限界を記載。

## 検証

- Marketplace JSONとconfig TOMLは当時Python 3.12 Dockerでparseしたが、ホスト上で適用される設定のため、現行方針では設定・構文確認ともホスト上で完結させる。Dockerの利用対象はPython等の開発環境・依存関係と開発用ソースコードの確認に限る。
- `citation-verification`スクリプトのPython構文と`--help`確認は前段で成功。外部API照会・公開書誌の実照合なし。
- 独立レビュー: Criticalなし。Research Agent Skillsが283個を含むこと、cacheがユーザー領域に保存されること、プロジェクト設定はtrusted projectで有効になることを明記するWarningを案内と計画に反映。
- `git diff --check`で今回の対象ファイルに空白エラーなし（CRLF設定の警告のみ）。

## 未確認

Codexアプリ再起動後のrepo Marketplace検出、remote ref取得、cacheへのPlugin展開、新規セッションでのSkill認識は未実行。Marketplace設定はプロジェクト単位の有効化であり、ファイル権限やサンドボックスの境界ではない。実際の使用時には個別Skillの通信・書込み・依存を確認する。

出典: [Codex repo-local Marketplaceと有効化](https://developers.openai.com/plugins/build/plugins), [Superpowers v7.0.2 manifest](https://raw.githubusercontent.com/obra/superpowers/v7.0.2/.codex-plugin/plugin.json), [Research Agent Skills v1.2.0 manifest](https://raw.githubusercontent.com/KalarisLabs/research-agent-skills/v1.2.0/.codex-plugin/plugin.json)
