# IO_ENV―Track_ENV 間の Zenoh 受け渡し構成案

- 状態: 今後の開発の主軸となる初期検証の構成方針。Zenoh SHM を利用する共有メモリ風の Pull 型を採用し、詳細設計・通信契約は未確定
- 作成日: 2026-12-11
- 対象: IO_ENV と Track_ENV の1対1接続による画像フレーム・初期化情報・追跡結果の受け渡し

> 今後の開発は、本書のIO_ENVとTrack_ENVをZenohで接続する構成を主軸に進める。コンテナ間データ交換はZenohに統一し、Zenoh SHMを利用する共有メモリ風のPull型を目指す。同一ホストではZenoh SHMによる転送最適化を利用し、別ホストではZenohのネットワーク転送を利用する。初期検証の範囲と構成を示す方針である。具体的なZenoh API、データ保持方法、通信契約は未確定。

## 目的

まずIO_ENVとTrack_ENVの間でZenohを使った画像データと追跡結果の受け渡しが成立するか検証する。ユーザー操作を伴うUIや動画シーク機能には踏み込まず、初期化情報は固定BBOXで与える。

## 構成案

IO_ENVとTrack_ENVを1対1で配置し、Zenoh上に画像領域、初期化情報領域、追跡結果領域を設ける。データ交換方式はZenohに統一し、別のコンテナ間IPCを併用しない。IO_ENVがデータを書き込み、Track_ENVが処理できるときに必要なデータをPullする。追跡結果はTrack_ENVが書き込み、IO_ENVが必要なときにPullする。

Zenoh SHM は同一ホスト上での転送最適化として利用する。別ホスト間では同じZenohのデータ交換を維持し、ネットワーク転送を使う。したがってアプリケーションのデータ交換はZenohに統一するが、SHM自体がホストをまたいで使われるわけではない。SHMを有効にするには利用するZenoh実装・パッケージがSHM機能を含み、実行時設定とコンテナ環境が対応している必要がある。

```mermaid
flowchart LR
    subgraph ENV["処理コンテナ"]
        direction TB
        IO["IO_ENV<br/>動画フレームを順次出力"]
        TRACK["Track_ENV<br/>画像を取得して追跡"]
    end

    subgraph ZENOH["Zenoh上のデータ領域"]
        direction TB
        IMG[("画像領域")]
        INIT[("初期化情報領域<br/>固定BBOX")]
        RESULT[("追跡結果領域")]
    end

    IO -->|"画像フレームを書き込む"| IMG
    TRACK -->|"処理できるとき画像を読む（Pull）"| IMG

    IO -->|"固定BBOXを書き込む"| INIT
    TRACK -->|"初期化情報を読む"| INIT

    TRACK -->|"追跡結果を書き込む"| RESULT
    IO -->|"追跡結果を読む"| RESULT
```

ここでいう「共有メモリ風」は、アプリケーションがZenoh上のデータ領域を読み書きし、Zenoh SHMが同一ホスト上の転送を最適化する構成を指す。アプリケーションがOS共有メモリやDocker IPCを直接扱うことは意味しない。画像はIO_ENVからZenohへ書き込み、Track_ENVがPullし、結果はTrack_ENVから書き込み、IO_ENVがPullする双方向のデータフローである。

## Track_ENV で利用する SOT

次の4種類の単一物体追跡（SOT）は、それぞれ独立したコンテナサービスに展開する。各サービスを Track_ENV と呼び、1つの Track_ENV で1種類の SOT を動かす方針とする。

- [HCAT](https://github.com/chenxin-dlut/HCAT)
- [MixFormerV2-SLightFC-vit](https://github.com/MCG-NJU/MixFormerV2)
- [Siam R-CNN](https://github.com/RWTHVision/SiamR-CNN)
- [DaSiamRPN](https://github.com/foolwood/DaSiamRPN)

各コンテナはそれぞれのモデルと実行環境を持ち、IO_ENV との画像・初期化情報・追跡結果の交換には Zenoh を利用する。初期検証は従来どおり IO_ENV と選択した1つの Track_ENV の1対1接続を対象とする。複数種類の同時稼働や結果の統合方法は未決定である。

各モデルの依存関係、重み、ライセンス、実行に必要なハードウェア、MixFormerV2 の対象モデルに対応する具体的な設定は、実装時に確認する。現時点で各コンテナの実装や動作は未検証である。

## SOT 候補の評価観点

候補の比較では、同一ベンチマーク・同一指標で追跡精度を確認し、計算効率と遮蔽後の再捕捉も評価する。公開値は計測条件が異なるため、速度を直接比較する際は機材と計測範囲をそろえる。以下の公開値は参考値であり、本構成での実測結果ではない。

- **追跡精度**：LaSOT の Success AUC、GOT-10k の AO などを用いる。
- **計算効率**：パラメータ数、FLOPs、処理速度を確認する。
- **遮蔽後の再捕捉**：再出現時に同じ対象を発見できるか、不在中の誤出力を抑えられるかを確認する。

| 候補 | 期待する特徴と評価観点 | 公開結果の参考値 |
| --- | --- | --- |
| [HCAT](https://arxiv.org/abs/2203.13537) | 階層的 cross-attention によるテンプレートと探索画像の照合で、追跡精度と計算効率を両立できるか。 | 著者実装の公表値は GPU 195 FPS、CPU 45 FPS。画像切り出しなどの前後処理を含まない。 |
| [MixFormerV2-S](https://arxiv.org/abs/2305.15896) | 予測トークンによる BBOX 推定と蒸留による小型化で、位置・サイズの精度を維持できるか。 | LaSOT Success AUC 60.6、CPU 30 FPS（Xeon Gold 6230R）。 |
| [LightFC-vit](https://arxiv.org/abs/2310.05392) | TinyViT と相互相関、軽量な BBOX 推定ヘッドを用い、精度向上が追加の計算コストに見合うか。 | 5.5M パラメータ、2.48 GFLOPs、RTX 3090 Ti で 202 FPS。著者報告では標準 LightFC より LaSOT Success AUC が3ポイント向上。[公式実装](https://github.com/LiYunfengLYF/LightFC) |
| [Siam R-CNN](https://openaccess.thecvf.com/content_CVPR_2020/papers/Voigtlaender_Siam_R-CNN_Visual_Tracking_by_Re-Detection_CVPR_2020_paper.pdf) | 初期対象の外観と追跡履歴を使う再検出で、長い遮蔽後の再捕捉と不在中の誤出力を評価する。再捕捉の比較対照としても検討する。 | VOT2018-LT F-score 66.8%、標準構成は V100 で 4.7 FPS。 |
| [DaSiamRPN-LT](https://arxiv.org/abs/1808.06048) | 類似背景を識別し、対象を見失った際に局所探索から広域探索へ切り替える。再捕捉率・復帰時間・誤再捕捉率を評価する。 | 長期追跡で 110 FPS（TITAN X）と著者が報告。 |

上の MixFormerV2-S と LightFC-vit は別々の比較対象として記載している。前節の `MixFormerV2-SLightFC-vit` との対応と、それぞれのコンテナ展開方法は未決定である。DaSiamRPN の長期追跡構成の採用方法も実装時に確認する。

## 初期検証の流れ

1. IO_ENVが動画ファイルを読み、先頭からフレームを順次Zenohへ書き込む。
2. IO_ENVが初期化情報として固定BBOXをZenohへ書き込む。
3. Track_ENVが処理可能なタイミングで画像フレームを読み取る。
4. Track_ENVが固定BBOXを初期位置として追跡を行う。
5. Track_ENVが追跡結果をZenohへ書き込み、IO_ENVが読み取る。

画像の読み取りはTrack_ENV主導のPullを想定し、相手の処理完了を待つ同期呼び出しにはしない。今回の検証ではシークバー、再生・一時停止操作、ドラッグによるBBOX指定UIを扱わない。動画は順次出力する。

## 今回の検証範囲

- IO_ENVとTrack_ENVの1対1構成
- Zenohを介した画像フレームの受け渡し
- 固定BBOXによる追跡初期化
- Zenohを介した追跡結果の返却
- 同期的な相手処理待ちを行わない読み書きの流れ
- Zenoh SHMを利用する共有メモリ風のデータ交換。別ホスト間ではZenohのネットワーク転送を利用

## 未決事項

- 画像フレームと固定BBOXの対応付け方法
- Track_ENVが遅れた場合の画像選択（古いフレームを順に処理するか、最新へ追いつくか）
- Zenoh上のデータの保持・更新・Pull読み取り方法と具体API
- 利用するZenoh実装・パッケージでのSHM機能の有効化方法、必要な実行時設定とコンテナ設定
- フレーム識別子、追跡結果の対応付け、メタデータ形式
- タイムアウト、通信断、欠落時の動作
- 固定BBOXの値と入力動画上での妥当性

## 未検証の範囲

Pull型のデータ交換とZenoh SHMの利用を目指すが、具体APIの採用、SHMの実行環境での有効化、および本構成での実通信の成立は今後確認する。
