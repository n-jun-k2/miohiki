# IO_ENVから描画済みフレームをZenohへ連続配信する

- Issue: #19
- URL: https://github.com/n-jun-k2/miohiki/issues/19
- 取得日時: 2026-12-01 14:17:41 JST
- 同期日時: 2026-12-01 14:17:41 JST

## Goal

IO_ENVがBBOXとTrack IDを描画した最終フレームを、確定したZenohフレームメタデータ契約に従って連続配信し、REC_ENV等の独立Consumerが受信できるPublisherを実装する。

本機能は既存の最新フレームQuery/Queryable（Issue #16）と並行して提供し、最新1枚取得の仕様を変更しない。Publisherの停止・遅延がIO_ENVの映像取得・表示を止めない構成とする。

## Context Pointers

- Issue #16: 最新1枚フレームのPull共有。連続配信とは別契約。https://github.com/n-jun-k2/miohiki/issues/16
- Issue #15: 最新フレームのプロセス内保持。https://github.com/n-jun-k2/miohiki/issues/15
- Issue #13: IO_ENVの動画取得・表示。https://github.com/n-jun-k2/miohiki/issues/13
- `src/io_env/`、`src/common/zenoh_frames.py`、`compose.yaml`、`docker/io-env/Dockerfile`：Publisherの実装箇所、Zenoh PoC、実行環境。
- [Issue #18: Zenohフレーム記録向けメタデータ契約](https://github.com/n-jun-k2/miohiki/issues/18)：通信キー・メタデータ・画像payload形式の前提契約。
- [Issue #20: REC_ENVでZenoh経由の描画済みフレームを記録する](https://github.com/n-jun-k2/miohiki/issues/20)：配信Consumerとしての統合先。

## Constraints

- BBOXとTrack IDを描画した最終フレームを入力とし、IO_ENVが単一の描画責務を持つ。Publisherは検出・追跡・描画を行わない。
- Zenohの連続配信方式、キー、画像形式、メタデータは、メタデータ契約設計Issueの合意結果に従う。Issue #16のQuery/Queryable契約を変更・流用しない。
- JPEG符号化やコピーの回数を抑え、CPU負荷とメモリ使用量を測定する。学習やGPUを必要としない。
- 送信失敗・Consumer不在・REC_ENV遅延時も、IO_ENVの取得・表示がPublisher完了を待って停止しない。送信側キューを用いる場合は上限とoverflow動作を明示する。
- 全生成フレームの無条件配送保証は前提にせず、連番等でPublisher側の欠落・破棄を識別できるようにする。
- Zenoh sessionは再利用し、終了時にPublisherとsessionを解放する。
- REC_ENVや保存処理は実装対象外とし、別Issueで扱う。

## Done When

- [ ] メタデータ契約に従い、複数IO_ENVを識別できる連続フレームPublisherを実装する。
- [ ] 送信payloadが描画済みフレームと整合し、連番・時刻・カメラ／実行識別子等が契約どおりである。
- [ ] Consumer未接続、Zenoh通信エラー、Publisher停止・再起動を検証し、IO_ENV取得・表示の継続を確認する。
- [ ] キューを設ける場合、上限、overflow時の動作、drop/sequenceカウンターを定義して検証する。
- [ ] Compose上で独立した受信テストConsumerと接続し、複数送信元、順序、重複／欠番識別を検証する。
- [ ] JPEG符号化回数、フレーム送信遅延、CPU／メモリ利用量を測定し、軽量性に関する制約との適合を報告する。
- [ ] 単体テストと異常系テストを追加し、READMEにPublisher設定、起動、キー・形式、動作確認方法を記載する。
- [ ] 実IO_ENVの描画済みフレームから独立ConsumerへのE2E確認結果と未検証事項を記録する。
