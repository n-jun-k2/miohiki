# Issue #40 調査記録

調査日: 2026-12-08
状態: 調査中。ユーザーが Codex 更新後のアプリ操作を確認中。

## 公式仕様

OpenAI 公式 [Package your plugin](https://developers.openai.com/plugins/build/plugins) では次を説明している。

- repo-scoped Marketplace は `$REPO_ROOT/.agents/plugins/marketplace.json` に配置し、ローカル Plugin の `source.path` は Marketplace root から `./` で始まる相対パスで指定する。
- repo Marketplace は Codex デスクトップアプリの Plugins Directory に表示され、CLI とデスクトップアプリの両方で local-marketplace plugin がサポートされる。
- `.codex/config.toml` の `[plugins."plugin-name@marketplace-name"] enabled = true` でそのプロジェクトのローカル Marketplace Plugin を有効化する。
- プロジェクトの `.codex/config.toml` は信頼済みプロジェクトでのみ読み込まれる。
- Plugin browser でのインストール後、Plugin ファイルは通常 `~/.codex/plugins/cache/$MARKETPLACE_NAME/$PLUGIN_NAME/$VERSION/` にキャッシュされる。Marketplace 設定とユーザー cache の場所は異なる。
- Marketplace ファイルを変えた後は Codex デスクトップアプリの再起動が必要。
- `codex plugin marketplace list` は Codex が検討している設定済み Marketplace と root の一覧を返す。repo-local Marketplace を Plugins Directory/CLI session が検出するかの直接証明として、このコマンド単独の結果を扱わない。

## ローカル構成・実行経路の確認

- Issue #39 は main にマージ済み。最新 main は `42d90c7`。
- 元の `D:\miohiki` は `design/18-zenoh-frame-metadata`、HEAD `af2f136`。この checkout に `.agents/plugins/marketplace.json` と `plugins/software-engineering-skills/.codex-plugin/plugin.json` は存在しない。`.codex/config.toml` は存在するが Plugin 設定行はない。
- Issue #40 の専用 worktree は最新 main `42d90c7` にあり、Marketplace と Plugin manifest が存在する。
- Issue #40 worktree の `.codex/config.toml` には `features.plugins = true` と `[plugins."software-engineering-skills@miohiki-local"] enabled = true` が存在し、Marketplace JSON の `software-engineering-skills` source は `./plugins/software-engineering-skills`。
- Windows Codex のユーザー設定には `[projects.'D:\miohiki']` と `trust_level = "trusted"` がある。従って root が信頼されていないことは、現在の root で project config が読まれない原因ではない。一方、Issue #40 worktree の信頼状態は別途確認が必要。
- WSL Ubuntu 26.04 から `codex.exe` を起動できたが、その実体は `/mnt/c/Program Files/WindowsApps/OpenAI.Codex_26.1120.6357.0_x64__2p2nqsd0c76g0/app/resources/codex.exe`。確認時 CLI は `0.171.0-alpha.13.2`。Linux ネイティブ Codex CLI は PATH 上に見つからなかった。
- WSL から `codex.exe plugin marketplace list` を実行すると、`openai-primary-runtime`、`openai-bundled`、`openai-curated` の3件が表示された。repo-local Marketplace が出ないことだけでは、repo Marketplace非対応とは判定できない。
- WSL から Issue #38 worktree で `codex.exe plugin list --json` を15秒実行したが応答がなく、タイムアウトした。CLI一覧でのロード・有効化は未確認。
- Codex 更新中との発話後に WSL から `codex.exe --version` を確認したところ `0.171.0-alpha.13.2` のまま。アプリ更新完了自体は未確認。Issue #40 worktree から `codex.exe plugin list --marketplace miohiki-local --json` を実行すると `{"installed": [], "available": []}` が返り、repo Marketplace / Plugin は列挙されなかった。
- Windows の `C:\Users\n-jun-k2\.codex\plugins\cache` には標準の3キャッシュルートはあるが、`miohiki-local/software-engineering-skills/local` は存在しない。Windows の個人 Marketplace `~/.agents/plugins/marketplace.json` も存在しない。
- Windows Codex のユーザー設定で確認できた trusted project entry は `D:\miohiki`。Issue #40 worktree の個別エントリは見つからなかった。公式設定資料では project config は trusted project のみでロードされ、project/worktree trust をパス単位で設定する。worktree が信頼済みとして扱われるかは実機では未確認。
- ユーザー報告: Codex 更新中に `/plugins` を実行したが、何も表示されず、Plugin は有効化されていないように見えた。アプリ更新完了の有無、実行した checkout のパス、CLI TUI/Desktop App の別は未確認。
- GitHub 上の Issue #38 は open で、Issue 本文では Done When の全8項目が未チェック。最新 main のローカル `worklog/tasks/issue-38-software-engineering-skills/task.md` は1〜6・8項目を達成、アプリでの利用確認である7項目を未達としている。調査Issue #40 の制約に従い、Issue #38 本文は変更しない。

## 独立レビュー

`critical_reviewer` が task/plan/research/report/worklog と根拠を確認。Critical なし。Warning として、(1) CLI `installed` / `available` が空でも worktree trust が未確認なので非対応の証明にはならない、(2) `/plugins` 実行時の checkout と CLI TUI/Desktop App の別が不明なので root checkout を原因確定できない、(3) Codex アプリ更新の完了が未確認であり、CLI version は発話後に確認したが旧値と同じ、と明確化する点を指摘。これらを report に反映した。Linux native Codex は PATH と標準配置先で見つからなかったとだけ記録し、WSL に存在しないとは断定しない。

## 原因候補と未確定事項

- 有力候補: Codex が `D:\miohiki` を開いていた場合、Issue #18 の古い checkout なので Marketplace と Plugin は存在せず、`.codex/config.toml` にも Plugin 有効化行がない。これは `/plugins` 無表示と整合するが、実行時の path は未確認のため断定できない。
- 別候補: Issue #40 worktree には設定があるが trust 状態は未確認。Windows user config で見つかった trusted entry は `D:\miohiki` のみ。公式資料では untrusted project は project `.codex/` を読み飛ばすため、worktree の設定が有効になっていない可能性がある。trust は変更しない。
- CLI の `installed` / `available` が空だったことは確認事実。ただし worktree trust や実行 path が未確認なので、repo Marketplace 非対応の証明とは扱わない。
- 更新中との発話後に確認した CLI version は `0.171.0-alpha.13.2` のままだった。アプリ更新自体が完了したかは未確認。Windows Plugin cache にも当該 Plugin はない。
- `/plugins` を実行した面（CLI TUI / Desktop App）と checkout path が未確認。

## 推奨される次の確認

未確認項目: ユーザーが `/plugins` を実行した checkout path と CLI TUI/Desktop App の別、Codex アプリ更新完了、Issue #40 worktree の trust 状態。更新中との発話後に確認した CLI version は `0.171.0-alpha.13.2` のままで、Windows Plugin cache に当該 Plugin は見つからない。

1. `/plugins` を実行した Codex の surface（CLI TUI または Desktop App）、プロジェクトの実 path、checkout HEAD を確認する。
2. `D:\miohiki` を開いていた場合、Marketplace 設定が存在する最新 main checkout と混同していないか確認する。専用 worktree は `D:\miohiki\.worktrees\issue-40-codex-plugin-marketplace-recognition`、HEAD `42d90c7`。
3. 専用 worktree を利用する場合、Codex が project/worktree を信頼済みとして扱うかを画面または安全な読み取り確認で確認する。trust 設定は変更しない。
4. Codex アプリ更新完了後、対象 checkout を開いて Plugins Directory の `Miohiki Project Plugins` と `software-engineering-skills` を確認する。必要ならアプリ再起動後に再確認する。
5. CLIでは対象 checkout から `codex plugin list --marketplace miohiki-local --json` を再実行する。`installed` / `available` と project trust を合わせて解釈する。
6. Plugin install/cache 作成、trust 設定変更、グローバル Marketplace 登録は Issue #40 の調査範囲では行わない。必要なら影響を提示して別途承認を得る。
