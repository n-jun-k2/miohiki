# Issue #21 実装報告

## 結果

開発中に見つかった範囲外課題を元Issueに混ぜず、重複を確認して独立Issue化し、依存を記録して独立作業を続ける手順をflow-development、create-task、AGENTS.mdへ追加した。Issue作成と新Issueの実装承認を分離した。

各タスクではPR作成後に自己レビューを行い、ユーザーにPR URLと確認事項を伝えてレビューを依頼する。重大問題が残る場合は通常PRを避け、安全ならドラフトPRを使い、PR作成自体が安全でなければ理由と再開条件を記録する。AIはマージしない。

## 検証・レビュー

- git diff --check: CRLF文書の末尾CRを許容する設定で成功。
- 独立レビュー: 2回の指摘を反映し、最終レビューでCritical・Warningなし。
- 自動テスト: 文書のみの変更のため未実施。

## PR・自己レビュー

- PR: https://github.com/n-jun-k2/miohiki/pull/22
- Commit: `d6264882e719644c62f0616e04849a6725d9e1eb`
- GitHub上の自己確認: base `main`、head `chore/21-discovered-issue-flow`、差分は本Issueの文書9ファイル。mergeable。
- PR diff check CI: 初回commit（eecd701）ではsuccess。最新commit（d626488）は確認時点でstatus pending、workflow run未登録。
- GitHubのレビュー依頼APIはPR作成者本人（`n-jun-k2`）への依頼を拒否（HTTP 422）。PR URLと確認事項をチャットでユーザーに直接伝えてレビューを依頼する。
- 独立レビュー最終結果: Critical・Warningなし。

## 残課題

ユーザーによるレビューとマージ。
