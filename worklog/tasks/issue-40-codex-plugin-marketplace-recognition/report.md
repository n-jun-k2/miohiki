# Issue #40 調査報告

## 結論

Codex は repo-scoped Marketplace とプロジェクト単位の Plugin 有効化設定に対応している。`/plugins` に何も出なかった理由はまだ確定していない。`D:\miohiki` が開かれていた場合、その checkout は Issue #18 の古い branch で Marketplace 設定と Plugin 本体がないため、有力な説明になる。Issue #40 worktree の trust 状態も未確認で、project config が読み込まれていない可能性がある。

## 確認した事実

- OpenAI 公式資料は `.agents/plugins/marketplace.json` と `.codex/config.toml` によるプロジェクト限定導入を説明し、project config は trusted project で読み込むとしている。
- `D:\miohiki` は `design/18-zenoh-frame-metadata` / `af2f136` で、Marketplace ファイルと Plugin manifest が存在しない。
- PR #39 マージ後の最新 main `42d90c7` と Issue #40 worktree には両方のファイルが存在する。
- Issue #40 worktree の `.codex/config.toml` は `features.plugins = true` と `software-engineering-skills@miohiki-local` の `enabled = true` を設定し、Marketplace JSON に Plugin を登録している。
- `D:\miohiki` にも `.codex/config.toml` はあるが Plugin 設定行がなく、Marketplace JSON と Plugin manifest もない。
- Windows Codex の trust 設定には `D:\miohiki` が trusted として登録されている。
- WSL から起動したものは Linux 版ではなく WindowsApps にある `codex.exe`。Codex 更新中との発話後に確認した version は `0.171.0-alpha.13.2` のまま。アプリ更新完了自体は未確認。
- Issue #40 worktree から `codex.exe plugin list --marketplace miohiki-local --json` を実行した結果は `{"installed": [], "available": []}`。worktree が trusted と認識されているかは未確認のため、この結果だけではrepo Marketplace非対応とは断定できない。
- Windows Plugin cache に `miohiki-local/software-engineering-skills` はなく、ユーザーの `/plugins` で何も表示されなかったという報告とも整合する。
- ユーザー報告: Codex で `/plugins` を実行したが、何も出なかった。CLI TUI/Desktop App のどちらで、どの checkout を開いていたか未確認。
- GitHub Issue #38 は open で、リモート本文の Done When は全8項目が未チェック。最新 main のローカル記録では1〜6・8を達成、7を未達と記録している。この不一致は本調査では修正しない。

## 未解決と次の対応

- ユーザーは Codex 内 `/plugins` で何も表示されなかったと報告。操作対象のプロジェクトパスと、CLI TUI/Desktop App のどちらで実行したかは未確認。
- Windows Codex の user config で明示的に trusted と確認できたのは `D:\miohiki`。Issue #40 worktree の trust 状態は未確認。project config は信頼済み project のみ読み込まれるため、有力な確認項目だが変更は行わない。
- 独立レビューで Critical はなし。CLI結果の解釈には worktree trust の確認が必要であり、root checkout が原因との確定はユーザーが実行したプロジェクトパス確認後に限る。また「更新後」と断定せず「更新中との発話後に CLI を確認、version は同じ。アプリ更新完了は未確認」と記録するよう指摘された。

- ユーザーが `/plugins` を実行したプロジェクトパスを照合し、正しい checkout を Plugins Directory で開いたときの表示を確認する。
- Issue #38 の Plugin 有効化・Skill ロード確認はまだ未達。Marketplace 設定の認識と実際のインストール/ロードを分けて判定する。
- `/plugins` を実行した checkout と CLI/Desktop App の別が不明なため、表示されなかった直接原因は特定できない。該当情報が分かった場合は Issue #38 の完了確認に反映する。

## 参照

- [OpenAI: Package your plugin](https://developers.openai.com/plugins/build/plugins)
- [OpenAI: Configuration reference](https://developers.openai.com/ja-JP/docs/config-file/config-reference)
- [Issue #38](https://github.com/n-jun-k2/miohiki/issues/38)
- [Issue #40](https://github.com/n-jun-k2/miohiki/issues/40)

## 2026-12-08 状態同期

調査の Done When 6項目は達成済み。Marketplaceがアプリで認識される直接原因は特定できなかったが、調査結果・未解決条件・Issue #38 への影響と再開手順を記録したため、本Issueの調査範囲は完了と判断した。GitHub Issue #40 のチェック欄を全件達成に同期し、completed としてクローズした。アプリ上でのPlugin/Skill認識はIssue #38の残件とする。
