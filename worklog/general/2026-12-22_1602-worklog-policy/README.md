# 作業ログ運用の相談

記録日時は 2026-12-22 16:02 JST。作業の記録を小さく保ちつつ、相談の経緯、Issue の工程間の引き継ぎ、調査の根拠を後からたどれる構成に決めた。

文書化の作業は [Issue #80](https://github.com/n-jun-k2/miohiki/issues/80) で追跡する。

## 決まった方針

| 保存先 | 運用 |
| --- | --- |
| [general/](../README.md) | Issue に紐づかない相談や短い作業は、`YYYY-MM-DD_HHMM-件名/README.md` に要点を残す。再現や再開に使う一時スクリプトは同じディレクトリに置き、入力と実行コマンドをメモに記載する。後から Issue 化した場合は元のメモからリンクする。 |
| [issues/](../../issues/README.md) | 番号だけのディレクトリを作り、`findings.md`、`plan.md`、`implementation.md`、`qa.md`、`review.md`、`summary.md` を必要な工程で作成・更新する。小さな作業は `summary.md` にまとめる。 |
| [reports/](../../reports/README.md) | 論文・技術調査ごとに `YYYY-MM-DD_HHMM-件名/` を作り、`report.md` に出典、要約、考察、次の確認事項を残す。収録できる論文 PDF は必要に応じて `papers/` に保存し、Issue 側の `findings.md` から調査結果を参照する。 |

- 工程を引き継ぐ際は、読むファイル、担当範囲と編集権限、期待する出力を渡す。読み取り専用の専門エージェントの結果はメインが記録する。
- レビュー後は `review.md` に指摘の対応状況と修正コミットを残す。引き継ぎが必要な修正の要点は `implementation.md`、再検証の結果は `qa.md` に追記する。
- タスクの目的と完了条件は GitHub Issue、承認済みの要件・設計・判断は `docs/`、実験の生データと生成物は `data/output/` に置く。

## ルールの参照順

[Codex ガイドライン一覧](../../../.codex/guidelines/README.md) から [引継ぎと成果物の扱い](../../../.codex/guidelines/worklog-policy.md) を開き、[作業ログ索引](../../README.md) で保存先を選ぶ。分類ごとの詳細は上の表から参照できる。
