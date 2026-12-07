# Issue #38 調査結果

調査日: 2026-12-07

## 上流 Plugin

- Repository: [kabiir90/Software-Engineering-Skills](https://github.com/kabiir90/Software-Engineering-Skills)
- 対象タグ: `v1.0.0`。MIT License (`Copyright (c) 2026 software-engineering-skills contributors`) を確認し、商用利用を含む利用・改変・配布が許諾されている。再配布時は著作権表示とライセンス文の同梱が必要。
- GitHub の [v1.0.0 release](https://github.com/kabiir90/Software-Engineering-Skills/releases/tag/v1.0.0) は短縮 commit `3e0a7bc` を表示。今回の上流基準をこのタグに固定。
- 上流 manifest: `.codex-plugin/plugin.json`。`skillsPath: "skills"` とスキル名の配列を宣言し、現行 Codex 公式の plugin scaffold が示す `skills: "./skills/"` と異なる。今回、現行形式で2スキルを登録し、上流 install/uninstall scripts や AGENTS ルールは採用しない。
- 上流 `project-discovery` はリポジトリの設定・依存・構造・テスト等を確認し、FACT / ASSUMPTION / OPEN / PROPOSAL を区別して discovery を作る。
- 上流 `requirements-engineering` はFR/NFR、actor/permissions、業務ルール、例外、Given/When/Then、要件とテストの追跡を定義。NFR の値・測定方法、未決事項を捏造しない方針を持つ。
- 今回は上記2スキルと必要な参照チェックリスト/カタログを適用した。このリポジトリ用テンプレートへのパス変更を `UPSTREAM.md` に記録し、MIT LICENSE を Plugin ディレクトリに保持する。
- ローカルに置いた Skill と参照資料は英語原文の一括コピーではなく、同じ役割と保護原則を残して日本語化・要約した派生版。

## Codex のプロジェクト限定設定

OpenAI 公式 [Package your plugin](https://developers.openai.com/plugins/build/plugins) は、repo marketplace を `.agents/plugins/marketplace.json` に置き、ローカル plugin の `source.path` を marketplace root 基準の `./` 相対パスに指定し、`.codex/config.toml` の `[plugins."plugin@marketplace"] enabled = true` で信頼済みプロジェクト内の有効化を指定する説明。plugin のローカル source path はリポジトリ内に保持できる。アプリ再起動後に認識確認する手順も記載。

## 既存フローとの責務

| 要素 | 既存の役割/導入後 |
|---|---|
| `flow-requirements` | ヒアリング、専門 Agent レビュー、合意/提案/未決の管理、保存先の決定。維持して Plugin Skills を呼び分ける。 |
| `project-discovery` | 既存資料/リポジトリの事実確認、制約・リスク・未決・提案の分離。 |
| `requirements-engineering` | 要件書をFR/NFR/業務ルール/例外/受け入れ/追跡の構造で仕上げる。 |
| `create-task` | 合意済み要件から GitHub Issue を作る。要件整理や要件承認とは分離する。 |
| `AGENTS.md` / guidelines | 承認・Git・記録・検証・Docker規則の正本。上書きせず、upstream installer も実行しない。 |

## 影響範囲と未確認

- `.agents/plugins/marketplace.json` と `.codex/config.toml` のみでプロジェクト plugin を登録/有効化。他プロジェクトやグローバル設定は編集しない。
- Codex plugin cache はユーザー領域に置かれることがある。これは marketplace の利用者スコープとは異なるため、README で区別する。
- アプリ再起動後の UI 表示・実際のSkillロードは、このホストのアプリ状態での確認が必要。ファイル検査だけで認識済みと扱わない。
- `requirements-specification-template.md` はひな形として維持。草案・未決要件は Issue の task worklog に置き、承認後に限って確定仕様を `docs/requirements/` に保存する。
