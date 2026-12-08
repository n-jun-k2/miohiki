# REC_ENVを追加してZenoh経由の描画済みフレームを記録する

起票済みIssue: [#20](https://github.com/n-jun-k2/miohiki/issues/20)。正本は worklog/tasks/issue-20-rec-env-recording/task.md。

## Goal

各IO_ENVがBBOXとTrack IDを描画してZenohへ出力するフレームを、専用のREC_ENVコンテナで受信し、コンテナ外の永続ストレージへ画像連番として記録できる環境を整備する。

REC_ENVを映像取得・表示・描画から分離し、複数のIO_ENVから届くフレームをカメラと実行単位で整理して保存する。記録が遅れたりREC_ENVが停止した場合にも、IO_ENVのリアルタイム取得・表示を不必要に停止させない。

## Context Pointers

- agent_log/requirements.md の「処理と表示」「保存と解析」：IO_ENVでBBOXとTrack IDを表示する方針、JPEG連番保存、日付・フレーム番号・実行ID・カメラIDによる整理案。
- src/common/zenoh_frames.py：Zenoh Query / Queryable による最新フレーム共有PoC。最新1枚の取得方式であり、連続記録の配送契約としてそのまま使えるとは限らない。
- compose.yaml、docker/io-env/Dockerfile、src/io_env/：既存のCompose・IO_ENV環境。
- docs/research/zenoh-poc-results.md：既存Zenoh PoCの検証結果。
- Issue #16：IO_ENVの最新フレームをZenohで外部へ提供する作業。現行はQuery / Queryableの最新1枚共有で、Push配信や全フレーム配送を対象外としているため、描画済みフレームの記録入力契約とは別に扱う。https://github.com/n-jun-k2/miohiki/issues/16
- Issue #15：IO_ENVの最新フレーム保持。https://github.com/n-jun-k2/miohiki/issues/15
- Issue #13：IO_ENVの動画取得・表示。https://github.com/n-jun-k2/miohiki/issues/13

## Constraints

- REC_ENVは、BBOXとTrack IDが描画済みの最終フレーム画像をZenoh経由で受信し、保存する。検出、追跡、画像への描画は行わない。
- 保存対象はIO_ENVの出力画像連番と、その画像を識別する最小限のメタデータとする。各環境の一般ログやDetection/SOT/MOTの個別結果保存は含めない。
- 既存要件案に沿いJPEG連番を記録形式とする。IO_ENV側PublisherがJPEG符号化済みバイト列を送信し、REC_ENVは再圧縮せずそのまま保存する契約を基本案とする。入力契約と異なる場合は実装前に形式を解決し、拡張子と実形式を一致させる。
- 複数IO_ENVのデータはカメラID・実行ID・フレームIDまたは連番で識別し、再起動・同時実行で既存ファイルを意図せず上書きしない。
- Zenohのキー、JPEGペイロード、カメラID・実行ID・フレームID・時刻、連続フレームの配送方式をREC_ENVの入力契約として明記する。Issue #16の最新1枚共有はそのまま録画入力に使わず、送信・受信間の欠落検出を定める。
- REC_ENVの出力先はComposeでホスト側ストレージへマウントし、コンテナの書き込み層だけに保存しない。
- REC_ENVの停止、ストレージ遅延、受信過負荷時にIO_ENVの取得・表示を止めない。受信キューは上限を設け、REC_ENVが受理したフレームは保存する。過負荷や通信断による未受信・欠落を記録成功と扱わず、連番の欠落やカウンターで可観測にする。送信元の全フレームが障害時も必ず届く保証は本タスクの前提にしない。
- 描画済みフレームを送るIO_ENV側Zenoh Publisherは本タスクの実装対象外とし、依存関係として扱う。合成PublisherはREC_ENV単体・異常系の試験に使うが、それだけではIO_ENVとの統合完了としない。上流Publisherのタスクが未作成・未完了なら依存Issueを明記し、実IO_ENVとのエンドツーエンド確認を完了条件として残す。
- 追加依存は必要性を確認して最小限にする。画像が符号化済みバイト列で届く場合は、REC_ENV内で画像処理ライブラリを導入せず保存できる構成を優先する。

## Done When

- [ ] REC_ENVが受け取るZenohキー・画像形式・カメラID・実行ID・フレームID・時刻等の最小契約と、連続フレームの配送・欠落検出方針を定義する。
- [ ] REC_ENVのDockerイメージとComposeサービスを追加し、設定可能なホスト側保存先へ書き込める。
- [ ] 複数のIO_ENV識別子を区別し、BBOX・Track IDが描画された受信画像をJPEG連番で保存できる。記録パス・ファイル名により実行・カメラ・フレームを識別できる。
- [ ] 制御された連番を送る試験Publisherから受理したフレームをすべて保存し、順序、欠落検出、過負荷時のカウンター、再起動時の上書き防止を確認する。送信フレーム全数の無条件配送を保証する試験とは区別する。
- [ ] Zenoh切断、無効ペイロード、ディスク書き込み失敗の挙動を定義する。正常停止では受理済みキューをflushし、強制終了で残った一時ファイルは完成画像として扱わない。
- [ ] REC_ENVの遅延・停止がIO_ENVの取得・表示を妨げないことを確認し、過負荷時のキュー上限・受理数・欠落を可観測にする。
- [ ] tests/rec_env/ 等に受信・保存・異常系の単体テストを追加し、Compose上で合成Publisherを使った統合確認を行う。さらに実IO_ENV Publisherと接続して描画済み画像を保存するエンドツーエンド確認を完了する。上流Publisherが未整備なら依存Issueを記録し、このDone Whenは未達として扱う。
- [ ] READMEにREC_ENVの起動、Zenoh設定、保存先Volume、出力ファイルの整理方法、記録停止方法を記載する。
- [ ] 実装・検証結果、未検証事項、残る上流依存をタスク記録に残す。
