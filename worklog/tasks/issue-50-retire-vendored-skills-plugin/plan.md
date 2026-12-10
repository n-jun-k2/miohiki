# Issue #50 実施計画

## 対象

- 外部コピー `plugins/software-engineering-skills/` の削除。
- `.agents/plugins/marketplace.json` と `.codex/config.toml` から当該Pluginの登録・有効化だけを削除。
- `.agents/skills/flow-requirements/SKILL.md` と README を更新し、既存のプロジェクト内要件整理フローを自己完結させる。
- Issue #38 のPlugin導入履歴と未達条件は履歴として保持し、廃止タスクとの関係を報告する。

## 保持するもの

- Superpowers と Research Agent Skills のMarketplace登録・有効化。
- `docs/requirements/` のテンプレートと既存要件資料。
- 過去のIssue/Plugin導入記録、ユーザー設定、グローバル設定、Pluginキャッシュ。

## 実施・確認

1. 最新 `origin/main` の専用worktreeで作業する。
2. 有効参照を検索し、対象Pluginだけを設定とSkillから外す。
3. ローカル要件整理手順に既存資料確認、根拠区分、専門レビュー、要件テンプレート利用を明記する。構成・データ経路の検討では図を要件と照合する。
4. Marketplace JSONをホストPowerShellでparseし、TOML設定、参照残り、資料保持、diffを確認する。
5. 差分と未検証点を独立レビューし、Issue #38/#40との関係を記録する。
6. mainへの直接pushを避け、承認済みIssue #50に対するPRを作成する。マージは人間に委ねる。

## 未実施

- TOML parserによる構文検証ツールの利用可否確認。
- 単体テストは文書・ホスト設定変更のみのため対象外。
- GitHub PRの独立確認、作成後の差分/CI確認。
