# IO_ENVの最新フレームをZenoh経由で外部コンテナに提供する

Issue: https://github.com/n-jun-k2/miohiki/issues/16

取得・同期日時: 2026-11-30 15:22:04 +0900

## Goal

IO_ENVがプロセス内メモリに保持する最新フレーム画像を、ZenohのQuery / Queryableによって、別の独立したコンテナから任意のタイミングで取得できるようにする。

既存のZenoh PoCの成果を活用し、IO_ENVの映像取得・表示処理を妨げないPull型のフレーム共有機能を実装する。

## Context Pointers

- `src/common/zenoh_frames.py`：既存のZenoh PoC実装。
- `src/io_env/`：IO_ENVの実装と、先行Issueで整備する映像取得・表示・最新フレーム保持処理。
- `src/service_a/`、`src/service_b/`：既存のZenoh検証用サービス。
- `compose.yaml`：コンテナ構成と接続設定。
- `docker/io-env/Dockerfile`：IO_ENVの実行環境。
- `tests/io_env/`、`tests/common/`：単体テスト。
- `agent_log/requirements.md`：現行要件、Zenohによるフレーム共有方針と未決事項。
- `agent_log/unit-test-policy.md`：単体テスト方針。
- `.codex/guidelines/coding-standards.md`：コーディング・設計規約。
- `docs/research/zenoh-poc-results.md`：既存PoCの検証結果。
- `README.md`：起動・検証手順。
- [Issue #15](https://github.com/n-jun-k2/miohiki/issues/15)：先行する最新フレームのプロセス内保持。

## Constraints

### 通信方式

- eclipse-zenoh==1.10.2を使用する。
- peer mode / TCPによる接続を使用する。
- listen・connect endpointを明示的に設定する。
- Query / QueryableによるPull型通信とする。
- Zenohセッションは取得要求ごとに生成せず、再利用する。
- 既存PoCの接続設定や共通処理を必要に応じて再利用する。
- Zenoh Router、Shared Memory、共有Volume、共有bind mount、共有IPCによる画像転送は行わない。
- Pub/SubによるフレームのPush型配信は行わない。

### フレーム提供

- 先行タスクで実装した最新フレーム保持機能を利用する。
- Queryに対して、応答処理で選択した時点の最新フレームを返す。
- フレームとメタデータの整合性を維持する。
- 映像取得・表示処理は、取得要求や応答の完了を待たずに継続する。
- 未公開状態、エラー応答、応答なし、タイムアウトを取得成功と区別する。
- 終了時にQueryableおよびZenohセッションを解放する。
- 画像の転送形式、メタデータ、通信キーについて正式仕様が未決定の場合は、検証用の暫定仕様として定義する。
- 暫定仕様をMOT_ENVとの正式な通信契約として扱わない。

### 実装・検証

- 実際に共通利用できる処理のみsrc/common/に配置する。
- フレーム管理処理とZenoh通信処理を分離する。
- 既存のDocker構成、uv依存管理、コーディング規約、単体テスト方針に従う。
- 既存のPoCサービスを利用してコンテナ間通信を検証する。
- 未決定事項に直接依存しない作業は保留しない。

### 対象外

- MOT_ENV本体の実装。
- 正式な通信契約の確定。
- 追跡結果の取得・描画。
- USBカメラ対応。
- 過去フレームの履歴管理。
- 全フレームの配送保証。
- RDMAとの統合および通信方式の自動切り替え。
- 性能最適化および正式な性能目標の達成。

## Done When

- [ ] IO_ENVからZenohセッションを確立し、Queryableを登録できる。
- [ ] 独立した別コンテナから指定キーに対してフレームの取得要求を行える。
- [ ] 応答から画像とメタデータを復元できる。
- [ ] 公開データと受信データの整合性を確認できる。
- [ ] フレーム更新後に新しい公開フレームを取得できる。
- [ ] 同一フレームを複数回取得できる。
- [ ] 取得側が停止してもIO_ENVの映像取得・表示を継続できる。
- [ ] 未公開、エラー応答、応答なし、タイムアウトを取得成功と区別できる。
- [ ] 終了時にQueryableとZenohセッションが解放される。
- [ ] 関連する単体テストが成功している。
- [ ] 既存PoCコンテナとの通信検証が完了している。
- [ ] READMEに接続設定、暫定データ形式、取得方法、検証手順を記載している。
- [ ] 実装結果、テスト結果、未検証事項をタスクの成果物に記録している。
