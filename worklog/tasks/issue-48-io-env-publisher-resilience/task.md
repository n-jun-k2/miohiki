# IO_ENVのPublisher障害時も映像取得・表示を継続する

- Issue: #48
- URL: https://github.com/n-jun-k2/miohiki/issues/48
- 取得日時: 2026-12-10
- 同期日時: 2026-12-10

## Goal
Zenoh Consumer未接続、通信エラー、Publisherの停止・再起動が起きても、IO_ENVのフレーム取得・表示を止めない障害処理を実装し、失敗・drop・復旧状態を確認可能にする。

## Context Pointers
- [Issue #19](https://github.com/n-jun-k2/miohiki/issues/19)：IO_ENVから描画済みフレームをZenohへ連続配信するPublisher本体。障害時継続の未達条件を本タスクへ分離する。
- [Issue #13](https://github.com/n-jun-k2/miohiki/issues/13)：IO_ENV動画取得・表示。
- `src/io_env/annotated_publisher.py`、`src/io_env/zenoh_publisher.py`：有界非同期queueとZenoh送信境界。
- `tests/io_env/`、`compose.yaml`、`README.md`：試験・コンテナ構成・利用手順。

## Constraints
- IO_ENVの取得・表示処理はPublisher処理、Zenoh接続、Consumerの応答を同期的に待たない。
- Consumer不在、瞬断、送信失敗、Publisher close/restartを区別し、失敗を握りつぶさず、drop/sequence等で観測できるようにする。
- retry/reconnectの有無、回数・間隔、終了条件、queue保持・破棄動作を実装前に定義する。全フレームの無条件配送は保証しない。
- 描画producerが未整備の場合はsynthetic frameやfake transportで独立部分を検証できるが、実IO_ENVへの統合完了とは扱わない。
- REC_ENVの保存処理、検出・追跡・描画処理、Zenohメタデータ契約変更は対象外。最終レビュー・マージは人間が行う。

## Done When
- [x] 例外・一時障害・Consumer不在時の回復方針（再試行、待ち時間、queue/drop、停止条件、観測情報）を定義する。
- [x] Zenoh Session/Publisherの初期化、送信、close/restart失敗を扱う実装と、障害がIO_ENV取得・表示へ伝播しない境界を整える。
- [ ] Consumer未接続、送信エラー、通信断・復旧、Publisher停止/再起動をテストし、drop/sequence/復旧状態を確認する。送信失敗・Publisher再生成はfakeで確認済み。Consumer不在と実通信断・復旧は未検証。
- [x] 異常時もフレーム取得・表示が継続することを、制御された試験で確認する。実IO_ENV統合がproducer未整備でできない場合は、その依存と未達条件を明記する。
- [ ] READMEに障害動作・運用時の状態確認方法を記し、単体テスト・Compose統合確認・独立レビューの結果と未検証事項をタスク記録へ残す。README・Docker image build・62件pytest・独立レビューは完了。Consumer通信を含むCompose統合確認は未完了。
