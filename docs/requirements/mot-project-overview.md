# 現在の要件と検討事項

機能要件・非機能要件・受け入れ条件を整理した現行の集約版は [MOT 要件定義書](mot-requirements.md) を参照してください。本書は背景・検討経緯・合意済み方針と提案を含む概要資料です。以下の提案や未承認の議論記録は、要件定義書に記載した合意事項と混同しないでください。

汎用 MOT の要件候補と専門レビューは [議論記録](https://github.com/n-jun-k2/miohiki/blob/f58ee48194f758cec9a1d2a3e399da98e4de1ca3/worklog/discussions/20261125-182408-mot-requirements/conclusion.md) を参照。以下に明記した後続の合意を除き、その候補は未承認。

SOT 軸の追跡と TAM の位置付けは [検討メモ](https://github.com/n-jun-k2/miohiki/blob/f58ee48194f758cec9a1d2a3e399da98e4de1ca3/worklog/discussions/20261125-182408-mot-requirements/tam-proposal.md) を参照。TAM の適用方法は未決定。

IO_ENV 単位の要件・仕様は [議論記録](https://github.com/n-jun-k2/miohiki/blob/f58ee48194f758cec9a1d2a3e399da98e4de1ca3/worklog/discussions/20261125-221359-io-env-requirements/conclusion.md) を参照。新しい提案は未承認。

IO_ENV は1デバイスにつき1インスタンスとし、複数台では台数分を起動する。従来の複数映像を1ウィンドウに並べる方針を変更した。[今回の設計検討](https://github.com/n-jun-k2/miohiki/blob/f58ee48194f758cec9a1d2a3e399da98e4de1ca3/worklog/discussions/20261128-222559-io-env-per-device/conclusion.md) の詳細は提案・未承認。以前の [設計候補](https://github.com/n-jun-k2/miohiki/blob/f58ee48194f758cec9a1d2a3e399da98e4de1ca3/worklog/discussions/20261127-221530-io-env-design/conclusion.md) は履歴であり、複数映像の配置を前提とする部分は現行方針に適用しない。保存機能は初期実装では一旦保留。対象環境や通信方式等は確認中。

コンテナ間通信は当初 RDMA ベースを検討したが、その後 [Zenoh への移行](../plans/zenoh-container-data-sharing.md) と [PoC](../research/zenoh-poc-results.md) を実施した。IO_ENV 初期実装では Zenoh Query / Queryable が候補であり、実 MOT との通信契約は未確定。

2026-11-29 の指示により、未決事項に影響されない合意済み機能から段階的に実装する。初期対象は動画ファイルまたは OpenCV デバイス入力、最新フレーム、表示1ウィンドウと表示無効、模擬 MOT と1対1、非同期の取得・結果取得・表示、設定可能な入力・解像度・FPS・接続先。Zenoh Query / Queryable は初期候補、映像保存は初期対象外。最新の有効な追跡結果を描画し、結果取得ができなくても映像表示を継続する。初期開発の順序は、単体取得・表示、最新フレーム公開、模擬 MOT の取得・結果公開、非同期結果取得・描画、複数 IO_ENV、実機、実 MOT 結合、性能評価。前回の初期実装はユーザーの指示により取り消し、新しいタスクワークフローから改めて進める。2026-11-28 の [調査報告](https://github.com/n-jun-k2/miohiki/blob/f58ee48194f758cec9a1d2a3e399da98e4de1ca3/worklog/reports/20261128_IO_ENV実装準備と進め方.md) は当時の履歴であり、表示方法等の未決扱いは今回の指示で更新された。正式受入に必要な契約と対象環境は引き続き未完備。

最終更新: 2026-12-02

## エージェント開発環境の検討事項

2026-12-02 に、`create-task` を起点とした複数タスクの並行調査・一括承認・Issue作成フローを検討・実装している。設計根拠は[議論結論](https://github.com/n-jun-k2/miohiki/blob/f58ee48194f758cec9a1d2a3e399da98e4de1ca3/worklog/discussions/20261202-1050-create-task-batch/conclusion.md)、実装タスクは [Issue #30](https://github.com/n-jun-k2/miohiki/issues/30) を参照する。

## 目的

リアルタイムのカメラ映像を対象に、Detection と SOT の結果を基に複数対象を追跡する。さまざまな SOT の実行環境を利用できる構成とし、MOT の中核処理の依存をなるべく減らす。

## 合意済みの方針

### 環境と役割

| 環境 | 役割 |
| --- | --- |
| IO_ENV | カメラ映像の取得・提供、追跡結果の取得と表示、映像の保存 |
| MOT_ENV | 処理の進行管理、Detection と SOT の結果の集約、Track ID と追跡状態の管理、SOT の制御 |
| DET_ENV | Detection の管理・実行と結果の返却 |
| SOT_ENV | 外部で SOT を起動・実行し、推定結果を返却する |

カメラから IO_ENV を経由して MOT_ENV にフレームを渡す。MOT_ENV が DET_ENV と SOT_ENV に実行を要求し、結果を受け取る。MOT_ENV は SOT の開始・停止などを制御する。異なる SOT 環境を利用するため、Docker 上で gRPC により管理する構想である。MOT の中核処理と通信・進行管理は分離する方針。

### 処理と表示

- カメラは1台以上を対象とし、IO_ENV は Linux ベースのコンテナで動作する。OpenCV を介してキャプチャーボードやカメラの映像を取得する。対象機器・バックエンドや複数台の上限は未決。出典は [IO_ENV の合意記録](https://github.com/n-jun-k2/miohiki/blob/f58ee48194f758cec9a1d2a3e399da98e4de1ca3/worklog/discussions/20261125-221359-io-env-requirements/conclusion.md)。

- 1デバイスにつき1つの IO_ENV を対応させ、複数デバイスの場合は台数分の IO_ENV を起動する。複数映像を1つの IO_ENV のウィンドウに並べる従来方針は変更する。

- 初期構成では各 Track の SOT を追跡の主体とし、Detection を新規対象の発見と、対応が明確な Track の確認・補正に使う。曖昧な Detection は無理に補正に使わず、その扱いは今後検討する。
- まず SOT と Detection の対応付けで実際に生じる問題を観察し、その結果に基づいて対策・評価候補を絞る。TAM は評価候補として残し、初期構成への組み込みは確定しない。詳細は [承認済み方針](sot-detection-evaluation.md)。
- Detection と SOT の実行間隔はパラメータで指定できるようにする。間隔は MOT_ENV が実際に処理したフレーム数を基準とする。
- リアルタイム性を重視し、処理が追いつかない場合はフレームを飛ばす。
- IO_ENV は MOT_ENV が持つ最新の追跡結果を取得し、BBOX と Track ID を映像に表示する。結果を映像フレームと同期して待つことはせず、時間差があってもそのまま表示する。
- SOT の位置を Detection で補正する場合、既存の SOT を停止し、Detection の BBOX を初期位置として新しい SOT を開始する。MOT の Track ID は引き継ぐ。

### 保存と解析

- 各コンテナのログを蓄積する場所を設ける。主な目的は追跡結果の精度・挙動の確認。
- 映像の保存はパラメータで有効・無効を指定する。保存する場合は、IO_ENV で取得したフレームを JPEG 画像として連続保存する想定。MOT で飛ばしたフレームも保存対象とする。
- 画像の保存先は日付とフレーム番号で整理する。再起動や複数カメラによる重複を避けるため、実行 ID・カメラ ID を途中に含める案がある。

## 提案中の設計

以下は検討材料であり、確定事項ではない。

- 各フレームにカメラ ID、フレーム ID、撮影時刻を付け、各環境の結果を照合する。処理順の番号も記録する。
- Detection を実行しなかった場合と、実行して検出がゼロだった場合を区別する。
- 解析用に Detection と SOT の結果、MOT の出力、対応付けの判断、SOT の開始・停止・再起動を記録する。モデルが出力しないスコア等は任意とする。
- 記録をコンテナ外のストレージに保存し、環境ごとに整理する。
- Detection と SOT の BBOX の切り替えや、同一クラスと BBOX の IoU を基準にした対応付けは具体案であり、未合意。
- 画像保存時の JPEG 品質を設定できるようにする。

## 未決定事項

- Detection と既存 Track の対応付け方法、閾値、複数候補の扱い。
- Track の新規作成、維持、消失・終了の条件と Track ID の採番方法。
- 出力 BBOX の選択方法、SOT の再起動・停止条件。
- Detection・SOT とも実行しないフレームや、結果の欠落・遅延・エラー時の扱い。
- フレームを飛ばす際の選択方法、SOT の処理間隔、開始・再起動に使用するフレームの保持方法。
- 各環境間の具体的な通信仕様、フレームの受け渡し、結果取得の周期。
- 解析データの形式、保存期間、画像保存が追いつかない場合の扱い。
- 追跡対象の種類、対象数、クラスの扱い、求める速度・精度。
