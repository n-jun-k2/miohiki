# Issue #32 repo-local Plugin導入計画

## 対象

- Superpowers v7.0.2 (`obra/superpowers`, MIT)
- Research Agent Skills v1.2.0 (`KalarisLabs/research-agent-skills`, manifest上MIT。各Skillに独自条件があるため選択時に個別確認)
- repo-local marketplace `.agents/plugins/marketplace.json`、プロジェクト設定 `.codex/config.toml`、優先指示 `AGENTS.md`、利用案内 `README.md`

## 適用範囲

ユーザーの明示指示により当初の「調査・計画まで」の制約を更新。プラグインはrepo-local Marketplaceに登録し、`INSTALLED_BY_DEFAULT`と`.codex/config.toml`のenabled=trueでこの信頼済みプロジェクト内だけ有効化する。Codexのユーザーキャッシュへの取得はMarketplace refresh時に起き得る。ユーザー全体での有効化やOS権限・ファイルアクセスを限定する設定ではない。

Research Agent Skillsはv1.2.0の283 Skillを含む。全てが候補としてロードされ得るため、要求に合う個別Skillだけ選び、そのライセンス、依存、通信先、書込み動作を確認する。導入が個別利用の承認を意味しない。citation-verificationを別途vendoringしたコピーは重複回避のため削除済み。

Superpowersはbrainstorming/plan/TDD/review等が既存wf系と部分的に重なる。既存のIssue範囲、approval.md、Git/worklog/test/Docker規則を優先し、必要な補助手順のみ使う。上流の必須挙動が衝突する場合はプロジェクト規則を守り、使用を止めて記録する。

## 完了条件・確認

- Marketplace JSONとTOMLをホスト上で構文確認し、2つの名前・固定ref・enabled=true・INSTALLED_BY_DEFAULTを確認する。MarketplaceやCodexプロジェクト設定はホスト上で適用される設定のため、設定と確認はホスト上で完結し、Dockerコンテナを起動しない。Dockerを使うのはPython等の開発環境・依存関係および開発用ソースコードの確認に限る。
- `AGENTS.md`に優先順位と個別Skill選択・権限確認を記載し、READMEに適用範囲、更新手順、キャッシュの保存先と限界を記載。
- 既存citation-verificationのvendoredコピーが存在しないことを確認。
- 独立レビューでCriticalなし。Warningは計画/案内で対処済み。
- Codexアプリ再起動後のMarketplace読込・実Pluginキャッシュ導入・新規セッションでのSkill認識は手動確認待ち。

## ロールバック

`.agents/plugins/marketplace.json`と`.codex/config.toml`の2 Plugin設定、今回のAGENTS/README追記だけを戻す。既存Skills/Agents、他の差分、stashやbranchは変更しない。ユーザーキャッシュのPlugin削除は別途Codex UIから行う必要があり、repoの設定削除だけではキャッシュを消さない。
