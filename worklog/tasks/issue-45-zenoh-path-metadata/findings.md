# Issue #45 設計レビュー記録

## 対象

- `design.md`: path schema、event semantics、時刻/順序、Sample伝播、分岐、サイズ上限、後続Issue引継ぎ。
- 設計範囲のレビュー。コード/テストは対象外。

## 指摘と対応

| 回 | 重大度 | 指摘 | 対応 | 状態 |
|---|---|---|---|---|
| 最終レビュー1 | Critical | `publish`を送信API成功後に記録するとSample送信後でattachmentを更新できず、同じSampleに記録不能。 | `publish`を送信API呼出し直前の発行試行と定義。API失敗はSampleへ書き戻せないためlocal diagnosticに分離。 | 解消。再レビューでCriticalなし。 |
| 最終レビュー1 | Warning | `read`/`process`の発生条件が曖昧。 | 出力作成に使った親Sampleのreadを1回、出力内容に関与する変換/判定をprocessと定義。複数親合成は対象外と明記。 | 解消。 |
| 再レビュー | Warning | `at`の共通説明とpublish直前時刻が不一致。「成功順」はpublish成功と誤読されうる。 | `at`をイベント観測点と定義。publishは送信API呼出し直前、他actionは完了時点。「成功順」を「発生順」へ修正。 | 対応済み。再レビュー回数上限のため追加再レビューなし。 |

## 残る制約

- `service`命名、時刻精度、32 event/5 KiB上限、拒否時の可用性は提案値/未決であり、#19/#20前に確認する。
- 複数の親Sampleを合成するDAG系譜は3-fieldの単一路線では表現できず、対象外。
- #18資料の承認状態と添付配置は別途確認する。
