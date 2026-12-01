# Issue #21 実装レビュー

対象: flow-development、create-task、wf-pr、AGENTS.md、Issue #21とtask.md

## 初回レビュー

- Critical: なし
- Warning: Issue作成の承認条件をflow-developmentとAGENTS.mdにも記す。
- 対応: 承認範囲・明示的な継続指示がある場合に起票し、それ以外は案と依存を記録して承認を得ると追加。

## PR運用の追レビュー

- Warning: Done WhenにPR後の自己レビュー・ユーザー依頼を追加する。
- Warning: 重大な問題がある場合のドラフトPR／PR中止条件を明記する。
- Warning: GitHub Issueとローカルtask.mdを同期する。
- 対応: Issue #21と各文書に完了条件・安全なドラフトPR・中止記録を反映し、task.mdをIssue本文から同期。

## 再レビュー

独立レビュー担当による再レビューでCritical・Warningなし。範囲外課題の別Issue化、Issue作成承認と実装承認の分離、依存記録、PRレビュー依頼とマージ境界が整合している。
