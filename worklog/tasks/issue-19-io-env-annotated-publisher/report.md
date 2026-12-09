# Issue #19 作業報告（PR #46 継続）

## 実装

- `AnnotatedFramePublisher`: 描画済みフレームをJPEG化し、最大2枚の非同期queueへ投入。queue full、encode失敗、shutdown時の破棄、送信例外をdropとして計上し、sequence欠番を残す。
- `ZenohFramePublisher`: Zenoh 1.10.2のSession/Publisherを再利用。keyは `miohiki/io-env/annotated-frames/v1/{io_env_id}/{camera_id}/{publisher_session_id}`。JPEG payloadとUTF-8 compact JSON attachmentを同じSampleで送信。
- attachment: Issue #18 identityとsource_time、寸法、overlay profileに加え、Issue #45の `{service, action, at}` path eventを格納。publish API呼び出し直前のUTC時刻を記録。
- Consumer/合成Publisher CLIを追加し、既存Dockerイメージを利用した別peer受信手順をREADMEへ追加。
- 現行IO_ENVにはBBOX/Track ID描画producerがないため、Capture生フレームを送信経路へ接続していない。

## 検証

- WSL2/DockerでIO_ENV lockを更新し、イメージbuild成功。
- `pytest --collect-only -q`: 50 tests collected、日本語case ID確認。
- `pytest -v`: 50 passed。
- 独立Zenoh peerのConsumerで合成Sampleを受信。JPEG payloadと同一Sampleのattachmentからkey、stream identity、unknown source_time、frame_seq、寸法、`io_env/publish/at` を確認。
- READMEの独立Consumer/合成Publisher CLIを別peer containerで実行。JPEG payloadとmetadata attachmentを受信し、手順の実動作を確認。
- source_timeのRFC3339 UTC形式（小数秒あり/なし）、clock_sync任意field、負のuncertainty拒否をテスト。
- PR #46へpushし、Draftを維持して本文を最新実装へ更新。
- GitHub combined status: status checkなし。Actions workflow run #55 `PR diff check`: success。
- 以前のsynthetic JPEG encoder単体測定: 1920x1080、quality 85、warmup 20後300回、平均2.028ms/frame、p95 2.337ms、平均104,379 bytes。Zenoh送信・実Capture・overlayを含まない。

## 独立レビュー

- Warningを受け、clock_syncの任意field保持、RFC3339検証、path時刻取得タイミング、queue投入時のsource_time deep copyを修正。
- 再レビューでRFC3339小数秒なしの有効例を許容する指摘を受け、正規の `T...Z` 形式を受け入れる修正を追加。
- 再レビューで出たRFC3339の小数秒精度制約を除き、`T...Z`形式・日時値の検証を維持。小数秒なし、ミリ秒、マイクロ秒をテストで確認。最終レビューで前回Warningの解消を確認。

## 未達・制約

- 実際のIO_ENV描画済みフレームから独立ConsumerまでのE2E。現行に描画producerがない。
- Consumer不在、通信断、Publisher再起動中のIO_ENV取得・表示継続確認。
- 複数Publisherの接続、順序、重複/欠番統合試験。
- Zenoh送信込みの遅延、CPU、メモリ測定。従来測定はencoder単体。

## 提出

- Draft PR #46: https://github.com/n-jun-k2/miohiki/pull/46
- PR mergeは実施していない。Issue #19は部分対応。
