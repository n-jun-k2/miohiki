# Issue #19 実施計画

- 対象ブランチ: `feature/19-annotated-publisher-followup`
- 起点: `origin/feature/19-annotated-publisher-partial` (`dd747d5`)
- 作業領域: `C:\Users\n-jun-k2\.codex\worktrees\issue-19-annotated-publisher\miohiki`

## 依存・前提

- Issue #45はOpenでDone When未達。pathイベント契約確定後にSample attachmentへIO_ENVのpublish要素を追加する。
- 現行IO_ENVにはBBOX/Track ID描画段がなく、最終描画フレームのproducerが存在しない。Publisherは描画処理を持たず、描画済みフレームを入力する境界で実装する。生フレームは配信しない。
- Issue #18の設計書は提案状態。identity/source_time/JPEG+JSON attachmentを実装契約として使う前に承認状態を確認する。

## 手順

1. Zenoh 1.10.2のPublisher APIと現行IO_ENV構成を確認する。
2. bounded queue、sequence/drop管理、JPEG化、Session再利用を独立して実装し、送信障害がフレーム取得・表示を塞がないようにする。
3. 描画済みフレームを供給する境界からpublisherへ渡す。既存の未描画経路を誤接続しない。
4. 単体・異常系・Compose Consumer検証とREADMEを更新する。
5. path契約確定後に同一Sample attachmentを追加する。描画producerが未整備なら実IO_ENV E2Eは未達として記録する。
6. IO_ENV単体テストと独立受信Consumerで通信、複数送信元、順序・欠番、停止・再起動を確認する。
7. README、task.md、findings.md、worklog、report.mdを同期し、Dockerで依存同期・build・pytest・Compose検証を実施する。

## Done Whenの判定方針

Issue #19の全Done Whenを対象とする。path attachmentは#45契約、実IO_ENV E2Eは描画済みproducerの可用性に依存する。直接依存が解消しない項目は独立して完了した範囲と分け、未達理由を記録する。

## 2026-12-09 再開記録

- Draft PR #46の最新ブランチを基点に追補作業ブランチを作成した。
- 未追跡だった従前計画は`plan.pre-followup.md`に保全した。
- Issue #45はGitHub上でOpenかつ設計Done When未達。path設計を独断で実装しない。
- IO_ENV Dockerで1920x1080 synthetic frameをJPEG quality 85で300回符号化。warmup 20回後、平均2.028 ms、p95 2.337 ms、平均JPEG 104,379 bytes。測定範囲はencoder単体で、Zenoh送信・Capture・BBOX描画を含まない。
- `src/`と`tests/`にBBOX/Track ID描画producerは見つからなかった。生frameをannotatedとして配信しない。

## 検証

- IO_ENVコンテナでpytest collect-onlyとpytest -vを実施する。
- Compose上の独立ConsumerでSampleを確認し、送信payloadとattachmentを検証する。
- カメラ・描画producerがない環境では実カメラE2Eを主張せず、未検証範囲を報告する。
