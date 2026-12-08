# Issue #38 実施計画

## 方針

プロジェクト専用 marketplace に Software-Engineering-Skills v1.0.0 の要件定義関連スキルを固定配置し、Codex 標準の `.codex-plugin/plugin.json` 形式で登録する。上流 manifest は `skillsPath` とスキル名配列を使い、現行 Codex の説明する相対パス形式と異なるため、そのまま依存せず必要な2スキルを vendoring する。導入元 URL、tag、MIT LICENSE は保つ。

## 作業

1. [task.md](task.md) の4項目と Git 基点を照合（メイン）。
2. v1.0.0 の `project-discovery`、`requirements-engineering` と参照・テンプレートを調査し、ライセンスと差分対象を記録（メイン）。
3. `plugins/software-engineering-skills/` に上記2スキル、依存する references、MIT `LICENSE`、由来とバージョンを記した `UPSTREAM.md` と Codex manifest を配置（メイン）。
4. `.agents/plugins/marketplace.json` と `.codex/config.toml` に repo-local 登録・有効化を追加（メイン）。既存2 plugin は維持する。
5. `flow-requirements` に discovery → 現行ヒアリング/専門レビュー → requirements engineering → 未決事項の承認 → 成果物保存の受け渡しを記述する。要件定義書テンプレートを `docs/requirements/` に追加し、README の利用方法を更新する（メイン）。
6. サンプル要求でフローを机上適用し、事実・推定・未決、FR/NFR、計測方法、受け入れ条件・追跡を確認する（メイン）。
7. JSON/TOML と manifest/Skill の相対参照、ライセンス表示、既存設定との競合をホスト上で検証（メイン）。アプリ上の読込可否は可能な範囲で確認し、未確認ならDone When未達として記録する。
8. `wf-review` 独立レビューと修正、report/worklog/Issue同期、レビュー可能なPR作成・CI確認（メイン）。マージはしない。

## 依存・停止条件

- 3–5 は v1.0.0 の実ファイル・依存参照確認後に着手する。
- 既存の要件合意を変更しない。未確定の数値やルールはサンプルでも未決のまま残す。
- `.codex/config.toml` と `.agents/plugins/marketplace.json` は repo 内のみを変更する。ユーザー/global 設定は触らない。
- UI上のプラグイン認識確認にアプリ再起動・Marketplace refresh が必要なら、他の成果をまとめてから手動確認点として報告する。

## Done When 対応

Issue の8項目を同順で証跡化。PR作成時点で達成できないアプリ読込や他プロジェクト無影響の確認は、推測で達成にせず未達理由を記録する。
