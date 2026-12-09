# Issue #19 実施計画

- 対象ブランチ: `feature/19-annotated-publisher-local`
- 起点: `origin/main` (`7fe0f55`)
- 作業領域: `.worktrees/issue-19-annotated-publisher/`

## 依存・前提

- Issue #45のpathイベント契約は設計中。契約確定後にSample attachmentへIO_ENVのpublish要素を追加する。
- 現行IO_ENVにはBBOX/Track ID描画段がなく、最終描画フレームのproducerが存在しない。Publisherは描画処理を持たず、描画済みフレームを入力する境界で実装する。生フレームは配信しない。

## 手順

1. Zenoh 1.10.2のPublisher APIと現行IO_ENV構成を確認する。
2. bounded queue、sequence/drop管理、JPEG化、Session再利用を独立して実装し、送信障害がフレーム取得・表示を塞がないようにする。
3. 描画済みフレームを供給する境界からpublisherへ渡す。既存の未描画経路を誤接続しない。
4. 単体・異常系・Compose Consumer検証とREADMEを更新する。
5. path契約確定後に同一Sample attachmentを追加する。描画producerが未整備なら実IO_ENV E2Eは未達として記録する。

## 検証

- IO_ENVコンテナでpytest collect-onlyとpytest -vを実施する。
- Compose上の独立ConsumerでSampleを確認し、送信payloadとattachmentを検証する。
- カメラ・描画producerがない環境では実カメラE2Eを主張せず、未検証範囲を報告する。
