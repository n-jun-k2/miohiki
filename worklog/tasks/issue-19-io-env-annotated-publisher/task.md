# IO_ENVから描画済みフレームをZenohへ連続配信する

- Issue: #19
- URL: https://github.com/n-jun-k2/miohiki/issues/19
- 取得日時: 2026-12-09
- 同期日時: 2026-12-09

## Goal

IO_ENVがBBOXとTrack IDを描画した最終フレームを、確定したZenohフレームメタデータ契約に従って連続配信し、REC_ENV等の独立Consumerが受信できるPublisherを実装する。

本機能は既存の最新フレームQuery/Queryable（Issue #16）と並行して提供し、最新1枚取得の仕様を変更しない。Publisherの停止・遅延がIO_ENVの映像取得・表示を止めない構成とする。

## Context Pointers

- Issue #16: 最新1枚フレームのPull共有。連続配信とは別契約。https://github.com/n-jun-k2/miohiki/issues/16
- Issue #15: 最新フレームのプロセス内保持。https://github.com/n-jun-k2/miohiki/issues/15
- Issue #13: IO_ENVの動画取得・表示。https://github.com/n-jun-k2/miohiki/issues/13
- `src/io_env/`、`src/common/zenoh_frames.py`、`compose.yaml`、`docker/io-env/Dockerfile`：Publisherの実装箇所、Zenoh PoC、実行環境。
- Issue #18: Zenohフレーム記録向けメタデータ契約。https://github.com/n-jun-k2/miohiki/issues/18
- Issue #45: Zenohフレームの処理経路メタデータ契約（PR #47でmainへ反映済み）。https://github.com/n-jun-k2/miohiki/issues/45
- Issue #20: REC_ENVでZenoh経由の描画済みフレームを記録する。https://github.com/n-jun-k2/miohiki/issues/20

## Constraints

- BBOXとTrack IDを描画した最終フレームを入力とし、IO_ENVが単一の描画責務を持つ。Publisherは検出・追跡・描画を行わない。
- Zenohの連続配信方式、キー、画像形式、メタデータは、メタデータ契約設計Issueの合意結果に従う。Issue #16のQuery/Queryable契約を変更・流用しない。
- IO_ENVが公開するSample attachmentには、Issue #45で定義する形式に従い、IO_ENVのpublishイベントをpathへ追加する。source_timeとpublishイベント時刻は意味を分ける。
- JPEG符号化やコピーの回数を抑え、CPU負荷とメモリ使用量を測定する。学習やGPUを必要としない。
- 送信失敗・Consumer不在・REC_ENV遅延時も、IO_ENVの取得・表示がPublisher完了を待って停止しない構成とする。送信側キューを用いる場合は上限とoverflow動作を明示する。
- 全生成フレームの無条件配送保証は前提にせず、連番等でPublisher側の欠落・破棄を識別できるようにする。
- Zenoh sessionは再利用し、終了時にPublisherとsessionを解放する。
- REC_ENVや保存処理は実装対象外とし、別Issueで扱う。

## Done When

- [ ] メタデータ契約に従い、複数IO_ENVを識別できる連続フレームPublisherを実装する。
- [ ] 送信payloadが描画済みフレームと整合し、連番・時刻・カメラ／実行識別子等が契約どおりである。
- [x] 各SampleのattachmentにIssue #45の契約どおりIO_ENVのpublish path要素が含まれ、画像payloadと同一SampleからConsumerが受信できる。
- [ ] Consumer未接続、Zenoh通信エラー、Publisher停止・再起動を検証し、IO_ENV取得・表示の継続を確認する。
- [x] キューを設ける場合、上限、overflow時の動作、drop/sequenceカウンターを定義して検証する。
- [ ] Compose上で独立した受信テストConsumerと接続し、複数送信元、順序、重複／欠番識別を検証する。
- [ ] JPEG符号化回数、フレーム送信遅延、CPU／メモリ利用量を測定し、軽量性に関する制約との適合を報告する。
- [x] 単体テストと異常系テストを追加し、READMEにPublisher設定、起動、キー・形式、pathメタデータを含む動作確認方法を記載する。
- [ ] 実IO_ENVの描画済みフレームから独立ConsumerへのE2E確認結果と未検証事項を記録する。

## 実施状況

- 2026-12-09: 契約非依存のJPEG化、有界キュー、sequence/drop計測、非同期送信境界を実装し、IO_ENV既存テストを含む検証を実施。
- 2026-12-09: Issue #45の設計PR #47がmainへマージ済み。Zenoh 1.10.2依存、JPEGとmetadata attachmentを同一Sampleで送るPublisher、path publish event、契約テスト、独立Consumer/Publisher CLIを追加。
- 2026-12-09: WSL2/Docker内でZenoh 1.10.2依存をlockし、IO_ENVテスト50件を収集・実行して全件成功。独立Zenoh peerコンテナ間でJPEG payloadとattachmentの同一Sample受信を確認。
- 2026-12-09: 独立レビューの指摘を修正（optional clock_sync、RFC3339時刻、publish時刻取得位置、source_timeのdeep copy）。最終再レビューで指摘解消を確認。
- 2026-12-10: Compose network上で2つの合成PublisherとConsumerを実行したが、containerが終了code 255となり検証できず。専用Docker network上では4 Sampleを受信し、異なる2 stream、Aのsequence `[0,2,2]`、duplicate `2`、missing `1` を識別（Compose Done Whenは未達）。
- 2026-12-10: 640x480合成JPEG 5,427 bytesを各Publisherで符号化。3件送信の一例でencode平均0.645ms/p95 0.908ms、Zenoh put API平均0.445ms/p95 1.225ms/max 1.225ms、process CPU 0.0027s、peak RSS 73,080KiB。put時間はdelivery acknowledgmentではなく、計測は合成画像・短い試験に限るためDone Whenの性能適合判断は未達。
- 未達: 現行IO_ENVにBBOX/Track ID描画producerがなく、描画済み入力・実IO_ENV E2Eを検証できない。Consumer不在・通信断・Publisher再起動時にIO_ENV取得・表示が継続する統合確認も未実施。
- 追加測定: synthetic 1920x1080 JPEG q=85 encoder単体300回で平均2.028ms、p95 2.337ms。Zenoh送信と実映像は含まない。
- 追加測定: 合成PublisherでZenoh put API呼出時間・process CPU・peak RSSを取得したが、短い合成試験であり実運用性能評価ではない。
