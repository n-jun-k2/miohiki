# Issue #45 設計報告

- Issue: [#45 Zenohフレームの処理経路メタデータ契約を設計する](https://github.com/n-jun-k2/miohiki/issues/45)
- 状態: 設計提案を作成。実装は行っていない。
- Pull Request: [#47 設計案](https://github.com/n-jun-k2/miohiki/pull/47)（レビュー待ち）
- PR自己確認: latest head `49c76c31953aec0f7971f8811d83d00876572b94`、base `main`、GitHub上mergeable。差分はこのタスクの7記録ファイル。combined commit statusは空（status checks未登録）。

## 成果

最小pathを `{service, action, at}` のイベント配列として提案した。pathは単一親から派生するSampleの処理系譜とし、入力Sampleは変更せず、派生出力ごとにpathをコピーする。read-only参照やrecord-onlyの証跡はConsumer-local log/manifestへ置く。`publish`は送信API呼出し直前の発行試行で、配送/送信成功を意味しない。時刻はイベント観測点、配列順が因果系譜の正本。分岐は独立path、無言の切り詰めは禁止。

上限案として最大32イベント、service ID最大64 ASCII文字、RFC 3339 UTC millisecond、compact JSON path最大5 KiBを暫定推奨値として定義した。超過時は該当派生出力のみ拒否して診断し、数値と拒否動作は#19/#20実装前に検証する。

## レビューと検証

`discussions/20261209-path-history/agenda.md`に3ラウンドの複数専門Agent討議と独立critical reviewを記録。最終レビューでCritical 1件を受け、publish成功記録の不可能性を修正。再レビューはCriticalなし。Warning 1件は時刻/順序の文言へ反映した。追加レビューは手順上の上限で未実施。

設計文書、Issue scopeとの整合、ファイル参照を目視確認。コード変更がないためDocker build/testは実施していない。`git diff --check` と staged diff checkは成功。

## 残る事項

- #18のGitHub完了状態とローカル設計書の「提案」表記に齟齬があり、pathを追加するmetadata/attachment位置はその確認後に決める。
- service IDの複数instance命名、時刻精度、path上限値・拒否時可用性は未検証。
- 複数親入力の合成系譜は対象外。
- 本成果は#19/#20の実装許可やIssue #18の仕様承認を意味しない。
