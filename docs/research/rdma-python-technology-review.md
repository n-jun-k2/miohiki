# RDMA Pull 検証の技術選定レビュー（方針承認・PoC 計画中）

2026-11-28 にユーザーが方針を承認し、pyverbs を第一候補として暫定採用した。Python 3.9 と 3.12 で同一バージョンを使用することは必須ではない。実環境での成立は未確認。

## 前提

サービス A（Python 3.12）と B（Python 3.9）を Python で実装し、両方向の固定画像 Pull を検証する。Python での実装を優先し、先行提案の C 共通ライブラリ必須という判断は保留する。

ユーザーは CPython の使用を許容している。CPython は Python の実装であり、pyverbs のネイティブ拡張やそのビルドで利用される Cython とは別である。サービス側は CPython で Python コードを実装する方針とし、拡張の互換性は各バージョンで確認する。

## 候補と判断

| 項目 | 第一候補・方針 | 状態と理由 |
|---|---|---|
| Python からの RDMA | pyverbs | 第一検証候補。両 Python 版の構築、必要 API、実通信は未検証。ネイティブ拡張と rdma-core に依存する |
| 代替 | ctypes によるネイティブ API 利用 | pyverbs が成立しない場合に検討。C 構造体・所有権の負担と、必要なら補助 C ライブラリを比較する |
| RDMA 基盤 | rdma-core / libibverbs | 現在の Linux イメージで導入済み。バージョン・provider の組合せは未固定 |
| 接続管理 | librdmacm | 候補。pyverbs からの必要 API と参照情報の交換手段は検証が必要 |
| 初期環境 | Linux + RXE | 候補。現行 WSL にデバイスはなく、コンテナの名前空間と接続の成立は未確認 |
| 本番相当の性能評価 | ハードウェア RDMA | RXE での成立後に別途実施 |

pyverbs は [rdma-core の Python API](https://github.com/linux-rdma/rdma-core/blob/master/Documentation/pyverbs.md) である。[PyPI 版 57.0](https://pypi.org/project/pyverbs/57.0/) は Python 3.10 以上を要求するが、これだけで Python 3.9 向けの他の配布・ソースビルドの可否は判断できない。対象の OS・Python・rdma-core・Cython の組合せを明示して調べる。

## 検証順序と採否判断

1. 各イメージで pyverbs を再現可能な方法で導入し、Python 3.9 と 3.12 の双方で必要な接続・MR・QP・READ・完了確認の API を利用できるか確かめる。import 成功のみで採用を決めない。
2. RDMA 対応 Linux で RXE の認識、権限、名前空間と到達性を確認する。RXE 自体が成立しない場合は、Python バインディングの不適合と区別する。
3. 固定画像で双方の READ 投稿、対応する成功 completion、試行識別子と受信バッファの画像一致を確認する。共有ファイルからの直接取得を成功と扱わない。
4. 正常系の所有権・寿命・停止方針を先に定義し、正常終了の後始末を確認する。続いて独立した接続で無効キー・切断・タイムアウトを検証する。タイムアウトを完了や安全な解放の根拠としない。
5. 両環境で再現可能な導入または必要な READ 操作が成立しない場合は、環境不備とバインディング側の制約を切り分けたうえで代替を比較する。実環境での結果なしに優劣や性能を断定しない。

各 READ の完了は取得側に通知されるため、公開側の再利用・登録解除には、各方向での新規投稿停止と、操作終結を確認した旨の通知・合意が必要である。通知喪失や異常時に安全な解放を確認できない場合は、領域を再利用しない。投稿失敗、失敗 completion、切断、完了不明を成功と区別する。

## 未決事項

- 対象 OS・CPU、各 Python と rdma-core・provider・Cython の具体的な版、導入・ビルド方法、デバイス公開・権限と memlock 上限。
- 接続方式、参照情報の交換形式とアクセス制御、タイムアウト・試行回数。
- Python での MR・バッファ寿命、並行処理、例外・接続断後の安全な後始末。
- 更新中の画像の整合性、複数 Consumer と実機 RDMA の性能。

## 参照

- [検証方針](../rdma-pull-validation-policy.md)
- [専門 Agent の議論](https://github.com/n-jun-k2/miohiki/blob/f58ee48194f758cec9a1d2a3e399da98e4de1ca3/worklog/discussions/20261128-200933-rdma-technology-review/conclusion.md)
- [rdma-core](https://github.com/linux-rdma/rdma-core)
