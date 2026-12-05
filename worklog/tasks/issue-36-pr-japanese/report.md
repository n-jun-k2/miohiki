# Issue #36 作業報告

## 変更

- Gitワークフロー規約に、PRタイトル・本文・テンプレートおよびPR差分内の人間向け説明文を原則日本語にする方針を追加。
- 機械可読な構文、識別子、ファイル名、コマンド、API名、公式名称、引用は必要に応じ原形維持し、読者向け説明は日本語で補う例外を明確化。
- `wf-pr` SkillとPRテンプレートを同じ方針に整合。

## 検証・レビュー

- `git -c core.whitespace=cr-at-eol diff --check`：通過。
- 独立レビュー：Critical/Warningなし。
- アプリケーションコードの変更がないため、Dockerビルドやアプリテストは未実施。

## 残作業

- PR #37: https://github.com/n-jun-k2/miohiki/pull/37
- commit: `834ece312ff988e9c9c13afb91c93ab3991501c5`
- PR本文・差分・base/headを作成後に照合。競合なし、CI `diff-check` 成功。
- PRの最終レビューとマージは人間に委ねる。
