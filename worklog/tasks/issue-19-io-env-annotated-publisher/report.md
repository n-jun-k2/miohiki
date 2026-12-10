# Issue #19 作業報告（PR #46 継続）

## 実装

- `AnnotatedFramePublisher`: 描画済みフレームをJPEG化し、最大2枚の非同期queueへ投入。queue full、encode失敗、shutdown時の破棄、送信例外をdropとして計上し、sequence欠番を残す。
- `ZenohFramePublisher`: Zenoh 1.10.2のSession/Publisherを再利用。keyは `miohiki/io-env/annotated-frames/v1/{io_env_id}/{camera_id}/{publisher_session_id}`。JPEG payloadとUTF-8 compact JSON attachmentを同じSampleで送信。
- attachment: Issue #18 identityとsource_time、寸法、overlay profileに加え、Issue #45の `{service, action, at}` path eventを格納。publish API呼び出し直前のUTC時刻を記録。
- Consumer/合成Publisher CLIを追加し、複数endpointから受信するstream別summaryと連番のduplicate/missing検出をREADMEへ追加。
- 現行IO_ENVにはBBOX/Track ID描画producerがないため、Capture生フレームを送信経路へ接続していない。

## 検証

- WSL2/DockerでIO_ENV lockを更新し、イメージbuild成功。
- `pytest --collect-only -q`: 55 tests collected、日本語case ID確認。
- `pytest -v`: 55 passed。
- 独立Zenoh peerのConsumerで合成Sampleを受信。JPEG payloadと同一Sampleのattachmentからkey、stream identity、unknown source_time、frame_seq、寸法、`io_env/publish/at` を確認。
- READMEの独立Consumer/合成Publisher CLIを別peer containerで実行。JPEG payloadとmetadata attachmentを受信し、手順の実動作を確認。
- 専用Docker network上で2つの合成PublisherとConsumerを同時実行し、4 Sampleと2 streamを受信。Aの `[0,2,2]` についてduplicate `2` とmissing `1` を報告し、Bを別streamとして分離。
- 合成Publisher計測例（640x480、JPEG 5,427 bytes）: 3 encode平均0.645ms/p95 0.908ms、Zenoh `put` API呼出平均0.445ms/p95・最大1.225ms、CPU 0.0027s、peak RSS 73,080KiB。put API時間はdelivery確認を含まず、実Capture/overlayの性能値ではない。
- source_timeのRFC3339 UTC形式（小数秒あり/なし）、clock_sync任意field、負のuncertainty拒否をテスト。
- PR #46へpushし、Draftを維持して本文を最新実装へ更新。
- GitHub combined status: status checkなし。Actions workflow run #55 `PR diff check`: success。
- 以前のsynthetic JPEG encoder単体測定: 1920x1080、quality 85、warmup 20後300回、平均2.028ms/frame、p95 2.337ms、平均104,379 bytes。Zenoh送信・実Capture・overlayを含まない。

## 独立レビュー

- follow-up review Warning: Done WhenのCompose条件を緩めてチェック済みにした記録を修正し、Compose network上の受信成功は参考結果として記録、Compose条件と運用性能評価は未達へ戻した。
- follow-up review Warning: 不正attachment/必須metadataの不正Sampleを成功扱いし得る指摘に対し、JSON object、必須identity、uint64 sequence、Zenoh key identity一致の検証をConsumerへ追加。集計関数の不正metadata除外テストも追加。
- second review follow-up: uint64上限とbool除外を追加し、reportのテスト数を55件へ同期。再検証・再レビュー結果を確認済み。
- Warningを受け、clock_syncの任意field保持、RFC3339検証、path時刻取得タイミング、queue投入時のsource_time deep copyを修正。
- 再レビューでRFC3339小数秒なしの有効例を許容する指摘を受け、正規の `T...Z` 形式を受け入れる修正を追加。
- 再レビューで出たRFC3339の小数秒精度制約を除き、`T...Z`形式・日時値の検証を維持。小数秒なし、ミリ秒、マイクロ秒をテストで確認。最終レビューで前回Warningの解消を確認。

## 未達・制約

- 実IO_ENV描画済みフレームからConsumerまでのE2E。合成Publisher試験のみ。
- Consumer不在、通信断、Publisher再起動時のIO_ENV取得・表示継続確認。
- Compose service間としての統合試験（今回の複数Publisher試験は専用Docker network）。
- 実カメラ・overlayを含む運用性能評価。今回の合成Publisher計測は短時間のAPI呼出参考値。

## 提出

- Draft PR #46: https://github.com/n-jun-k2/miohiki/pull/46
- PR mergeは実施していない。Issue #19は部分対応。

## 2026-12-10 最小画像表示経路

- `io-env` のCapture画像を既存の有界Publisherへ渡し、Compose上の `io-env-viewer` が別コンテナでZenoh受信・JPEG表示する経路を追加。
- 現行Capture画像はrawのためmetadataを `overlay_profile: raw` とする。Issue #18の既存annotated key prefixは維持。
- 確認: IO_ENV/Viewer Docker build成功、Compose設定成功、`pytest --collect-only` 58件、`pytest -v` 58 passed。
- 独立レビューでZenoh起動失敗によりCapture開始が阻害されるWarningがあり、起動失敗時も表示を続けるよう修正。再レビュー待ち。
- 確認: 別DockerコンテナのZenoh PublisherからViewer本体へraw JPEGを配信し、受信後のJPEG decodeで `48x64` 画像を確認。GUI関数のみテスト用に置き換えたため、実ウィンドウ描画と実IO_ENV Captureからの通し確認は未実施。
- 制約: 現行PublisherはJPEG符号化をsubmit呼び出し側で行うため、その処理時間はCapture側にかかる。実映像での影響は未測定。
- 独立レビュー再確認: Zenoh初期化失敗時のCapture継続は解消。同期JPEG符号化と実IO_ENV Capture/GUIのE2EはWarningとして残る。Criticalなし。
