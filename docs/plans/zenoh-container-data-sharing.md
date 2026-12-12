# Zenoh によるコンテナ間データ共有への移行計画案

状態：2026-11-28 に移行計画を承認。ユーザーの追加指示により不要な RDMA 実行コードと設定を削除し、資料は保持した。実装と確認結果は [PoC 検証記録](../research/zenoh-poc-results.md) を参照。以下は策定時点の計画であり、実施済み／未実施は検証記録を優先する。

## 現状と維持する条件

- サービス A は Python 3.12、B は Python 3.9。各サービスは独立したイメージと uv の依存定義を持つ。共通コードは `src/common/` に置く。
- 現状は両サービスが起動メッセージを表示して待機する。RDMA の双方向 READ は未実装。`rdma_control.py`、`rdma_probe.py`、関連テスト・調査・設計を保留して保持する。
- 現在の Compose は両サービスに同じ `data/` をマウントしている。これは画像入力用であり、通信に使用しない。検証では受信側の共有ファイル読み込みを成功と誤認しないよう、サービスごとに別の入力だけを与える構成を第一候補とする。データ転送に共有 Volume、共有 bind mount や IPC 名前空間を使用しない。
- 既存のディレクトリ構成と開発ルールを維持する。`data/` の HD・FHD・QHD の画像を検証用入力として利用する。

## 技術選定

| 項目 | 提案 | 状態・根拠 |
|---|---|---|
| Python バインディング | `eclipse-zenoh==1.10.2` を両サービスの第一候補 | [PyPI 配布情報](https://pypi.org/project/eclipse-zenoh/1.10.2/) は Python 3.8 以上、Linux x86-64 向け CPython 3.9 以降の abi3 wheel を掲載。現行 A（3.12.16）と B（3.9.25）で `uv pip install --dry-run --only-binary :all:` が候補を解決した。実インストール・import・通信は未検証 |
| 接続 | Zenoh peer mode、TCP、明示的な listen / connect endpoint | 中央 router 不要を第一候補とする。初期構成では Compose のサービス名と固定ポートを使い、multicast 発見への依存を避ける。起動順序・再接続は検証する。[Zenoh deployment](https://zenoh.io/getting-started/deployment/) |
| データ取得 | Query / Queryable | 双方が自分の画像に対する Queryable を持ち、必要時に相手へ query を送る。公開側アプリの応答処理が必要。これは Pull 型の操作だが RDMA One-Sided READ ではない。[Zenoh の Queryable の説明](https://github.com/eclipse-zenoh/zenoh/blob/main/examples/README.md) |
| 共有メモリ | 初期検証では無効化を確認 | 最適化の対象外。設定と実際の経路を対象バージョンで確認する |
| データ形式 | 画像の元バイト列と、サイズ・ハッシュ・画像 ID・世代のメタデータ | 画像をデコードせず完全一致を検証。メタデータと画像の対応は同じ応答内で保つ。具体的なエンコード形式は詳細設計で決める |

`eclipse-zenoh` は Rust 製実装の Python バインディングであり、ネイティブ wheel に依存する。ホスト RDMA デバイスは不要だが、OS・CPU・glibc と対象 wheel の互換性は残る。[zenoh-python](https://github.com/eclipse-zenoh/zenoh-python)

## 構成案

```mermaid
flowchart LR
    subgraph A["Service A / Python 3.12"]
        QA["Queryable A"]
        MA["画像 A：メモリ保持"]
        GA["取得処理 A"]
        QA --- MA
    end
    subgraph B["Service B / Python 3.9"]
        QB["Queryable B"]
        MB["画像 B：メモリ保持"]
        GB["取得処理 B"]
        QB --- MB
    end
    GA -->|"Query"| QB
    QB -->|"画像・メタデータ"| GA
    GB -->|"Query"| QA
    QA -->|"画像・メタデータ"| GB
```

例としてキーを `miohiki/service-a/frame` と `miohiki/service-b/frame` に分ける。各プロセスが画像をメモリに保持し、Query の到着時に対応する時点の画像を応答する。発行側の処理停止中の応答や、発行側停止後のデータ保持は保証しない。

初期の取得対象は「問い合わせを処理した時点の最新フレーム」を第一候補とする。ID 指定で過去フレームを取得するか、履歴容量を持つかは未決定。3 フレームの更新検証では、応答にフレーム ID と世代を含め、要求時の取得結果を確認する。更新中の応答が画像とメタデータの混在にならないよう、不変スナップショットの受け渡しを検討する。取得された画像が常に最新であることや、全フレーム配送は保証しない。

## 想定変更対象

- `src/common/`：Zenoh セッション、Queryable と Query、メモリ上の画像保持、応答と照合に必要な最小限の共通処理。
- `src/service_a/`、`src/service_b/`：各サービスの入力画像、キー、接続設定と実行処理。各 `pyproject.toml`・`uv.lock` に依存を個別に追加。
- `compose.yaml`：TCP peer 接続、必要な環境変数と各サービス独立の画像入力。共有 IPC やホストネットワークは使わない。RDMA 用の `compose.rdma.yaml` は保留して残す。
- `tests/`：メタデータ、画像保持、エラー処理に加え、実コンテナ間 Query / Queryable の検証。
- `README.md`：起動・確認・停止手順、入力準備、未検証事項を追記。

## 実施順序と検証計画

| 順序 | 内容 | 成功条件 | 依存 |
|---|---|---|---|
| 1 | 両 Python への導入 | uv lock とイメージビルド後、各コンテナで import・バージョン確認。環境と wheel を記録 | 設計・計画の承認 |
| 2 | peer 接続 | router なし、TCP、異なるコンテナ・ネットワーク名前空間で A/B を接続し、相互の Queryable へ query / reply が到達 | 1 |
| 3 | 固定画像の双方向 Pull | 方向別に異なる画像を公開。受信バイト列・サイズ・SHA-256・ID と発行側の期待値を照合し、両方向が成功 | 2 |
| 4 | 解像度別検証 | HD・FHD・QHD の各画像を両方向で照合。検証画像のハッシュとサイズを記録 | 3 |
| 5 | 3 フレーム更新 | 各フレームの世代・ハッシュと応答の整合を確認。更新中の query でも混在や破損がないことを検証 | 4、更新・取得の仕様決定 |
| 6 | 性能測定 | データサイズ・方向・回数・同時数・ウォームアップを記録し、query 開始から受信完了までの p50/p95/p99、成功数・失敗数、スループット、両プロセスと必要に応じコンテナの CPU を測定。候補は [プロファイリング技術選定案](https://github.com/n-jun-k2/miohiki/blob/f58ee48194f758cec9a1d2a3e399da98e4de1ca3/worklog/reports/20261128_zenoh-profiling-selection.md) | 3〜5 |

各段階で起動直後の未準備、応答なし・タイムアウト、相手停止、空または複数応答、再接続を成功と区別する。接続・query のタイムアウトと再試行は有限にする。実測値の合格閾値、試行回数、負荷条件は合意してから性能を判定する。CPU は測定方法と両サービスの内訳を記録し、性能値を RDMA の結果と同一視しない。

## 未決定事項

- 取得 API は最新のみか、フレーム ID 指定や履歴取得も初期対象にするか。
- 3 フレームの更新タイミング・周期、取得タイミング、画像の保持容量。
- バイナリ応答とメタデータの具体的な形式・上限、タイムアウト・応答なし・重複の扱い。
- 具体的な測定回数、ウォームアップ、同時取得数、CPU の測定手法、許容値。
- 画像入力の渡し方：サービス別の独立した読み取り専用 bind mount、または検証用イメージへの同梱。いずれも通信経路としては使わない。
- 実運用での認証・アクセス制御は別途検討。初期の公開範囲と TCP エンドポイントは検証環境に限定する。

## 今回の確認範囲

公式資料の調査、既存ファイルの確認、両コンテナでの wheel 解決ドライランのみ。パッケージ導入、Zenoh 実装、データ転送、性能測定は行っていない。
