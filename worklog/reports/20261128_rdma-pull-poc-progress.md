# RDMA Pull PoC 実装・調査状況

状態：ユーザーの指示により開発を一旦保留。双方向 RDMA READ は実装・検証されなかった。実行コードと RDMA 専用 Compose 設定は削除し、調査・設計を保持する。[Zenoh 移行計画](../../docs/plans/zenoh-container-data-sharing.md)は承認済み。

- 承認されたメモリ登録、参照情報交換、RC QP および READ 数の条件を詳細設計に反映した。
- 制御メッセージの TCP フレーム化と、サイズ超過・切断の基本テストを追加した。Python 3.9 と 3.12 の一時コンテナでテストを実行した。
- 現在の WSL には `/dev/infiniband` がなく、デバイス・RDMA 接続・READ・リソース解放の実機試験は未実施。
- Python 3.9.25 / Debian 13 の一時コンテナで、rdma-core v44.0 を Cython 0.29.37 でビルドし、ビルドツリーのライブラリを指定して `pyverbs.cmid` を import できた。コンテナイメージへの導入と対象デバイスでの動作は未確認。
- PyPI 版 pyverbs 57.0 は Python 3.9 の要求条件を満たさない。
- Python 3.12.16 / Debian 13 では PyPI 版 57.0 と 59.0 の通常ビルドが Cython 3.3.2 による構文エラーで失敗。59.0 は Cython 3.0.12 でビルドできたが、実行時 libibverbs が要求される `IBVERBS_PRIVATE_59` を提供せず import に失敗した。適合する rdma-core ランタイムとの組合せは未検証。
- Python 3.12 / rdma-core v44.0 / Cython 3.0.12 は Cython の関数ポインター例外仕様の不一致によりビルドできなかった。Python 3.9 で import できた組合せをそのまま両サービスに採用できるとは確認できていない。
- `src/common/rdma_probe.py` を追加し、現イメージで pyverbs がない場合に失敗を明示できることを確認した。現イメージへの pyverbs の導入はまだ行っていない。
- rdma-core v44.0 の `CMID.post_read` は context に NULL を渡し、呼び出し元による投稿 ID の指定を提供しない。送信完了は `get_send_comp` が返す WC を確認する設計だが、対象環境と版の実行確認は未実施。同時発行を 1 件に制限する場合の対応づけとタイムアウトを引き続き検討する。

出典：[rdma-core v44.0 の cmid 実装](https://github.com/linux-rdma/rdma-core/blob/v44.0/pyverbs/cmid.pyx)、上記一時コンテナでの実行結果。
