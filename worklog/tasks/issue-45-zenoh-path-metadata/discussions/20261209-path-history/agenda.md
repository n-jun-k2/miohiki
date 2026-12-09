# 議題: Zenoh frameのpath履歴を最小契約で表現する

- 状態: 設計提案。Issue #45の承認範囲内。コード実装は対象外。
- Issue: #45 — https://github.com/n-jun-k2/miohiki/issues/45
- Goal: IO_ENVから後続サービスまでの処理・参照履歴を追える簡素なpath metadata契約を設計する。
- Context: `worklog/tasks/issue-18-zenoh-frame-metadata/design.md`、`worklog/tasks/issue-19-io-env-annotated-publisher/task.md`。
- Issue #18の設計資料は「提案」と記す一方、Issue自体は完了扱い。承認済み契約と仮定しない。

## 論点

1. `{service, action, at}` の最小event形と安定したservice識別子。
2. publish/read/process/recordの意味、read-only Consumer・派生Sample・branchの伝播。
3. event timestamp、source_timeとの差、配列順と時計同期の限界。
4. pathサイズ上限とsilent truncationを避ける上限超過動作。
5. #19/#20の後続変更と依存関係。

## Round 1 — 独立意見

各Agentには互いの意見を見せず、提案・根拠・代替・リスク・未決・出典を依頼した。

- software_architect: 3-field順序配列、安定service ID、RFC3339 UTC、配列順を因果順とする。immutable Sampleから派生出力時のみpathをコピーし追記。上限超過は黙って切らない。上限値・超過動作は未決。
- requirements_analyst: read-only参照は元Sampleに残せず、Consumer側local log。後続Sampleでpathを引き継ぐ場合のみread/process等を記録。record-onlyは保存manifestが自然。#18提案状態を尊重。
- critical_reviewer: record成功地点を定義すべき。service安定ID、同一serviceの反復、branch、read-only履歴の限界、pathのbyte/depth上限と超過拒否の責務が論点。trace/spanは最小案に対して過剰。

## Round 2 — 相互レビュー

- software_architect: read-onlyはlocal log、record-onlyはmanifestという切り分けに合意。recordは永続化成功点。派生出力ではread/process/publishの意味を定義。32 event/64 ASCII ID案は候補だがbyte上限値の根拠不足。
- requirements_analyst: 3-field event・Sample immutableに合意。pathへreadを追記するのは派生出力に関与したreadだけ。record-onlyはmanifest。上限超過でrejectする場合、規範上限と可用性影響を示す。
- critical_reviewer: 同一serviceの購読再送や素通しではread/processの意味が曖昧。processなしのread→publishもあり得る。publish成功点はZenoh送信API受付に限り配送と混同しない。上限候補は根拠不足で暫定値として扱うべき。

## Round 3 — 再検討

- software_architect: pathを新Sampleの系譜と定義。read-onlyはlocal log。recordは永続化成功後、後続Sampleを生成する場合のみpathへ反映。32 event/64 ASCII ID/byte cap案を提案値とするが、固定時刻精度・上限値を実測済みと誤認させない。
- requirements_analyst: 同案に合意。実際に完了したread/process/publishだけを追記し、record-onlyはmanifest。`at`は各action完了点。上限超過は無切り詰めで派生出力reject、値は未検証提案。
- critical_reviewer: pathを出力系譜に限定しread-onlyとrecord-onlyを分離する方針に合意。常にprocessがあるとは限らず、実際に起きたactionだけを追記する。publishはローカルsend受付で配送成功を意味しない。上限値は暫定推奨、reject対象はその派生出力だけに限定する。最大JSON bytesも明示すべき。

## 統合

- 推奨案は `{service, action, at}` の3-field配列。`at`はUTC RFC 3339 millisecond、配列順が処理系譜。Sampleを変更せず派生時にcopy-on-output。
- 全員が支持: read-onlyは共有pathに残らない、recordは永続化成功点、clock syncを保証しない、silent truncationをしない。
- Round 2/3で具体化: action追加点、素通し・変換の差、publish API受理と配送の差、record manifestとSample pathの役割、branch isolation。
- 32 events/64 ASCII service ID/5 KiBを暫定推奨値として本文に置き、拒否対象を超過した派生Sampleに限定。値は実測未検証で、#19/#20前に可用性・serialisationを検証する。
- Issue #18の承認状態はこの討議で照会していない。ローカル設計書は提案状態と記すため、pathのattachment配置は#18確認後とする。

## 最終レビュー

critical_reviewer初回最終レビュー: Critical 1件（publishをAPI成功後とすると送信済みSampleへ記録できない）を指摘。publishを送信API呼出し直前の発行試行と定義し、呼出し失敗はlocal diagnosticへ分離した。Warning（read/process条件）には出力に使った親readを1回、出力内容に関与する変換・判定のみprocessと定義し、複数親合成は対象外とした。

critical_reviewer再レビュー: Criticalなし。Warning 1件（`at`の共通説明がpublishの直前観測と他actionの完了観測を混同、「成功順」がpublish成功と誤読されうる）を指摘。`at`をイベント観測点時刻とし、publishはAPI呼出し直前・他actionは完了時点と明記。「成功順」を「発生順」へ修正。再レビュー回数上限により、その後の追加レビューは行っていない。

## 外部資料

本討議では新規の外部仕様調査を実施していない。Zenoh attachmentのopaque性・Sample API挙動は #18 research/design の記載を参照しており、実環境round-tripは未検証。
