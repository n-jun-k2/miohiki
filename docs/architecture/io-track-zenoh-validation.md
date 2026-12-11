# IO_ENV―Track_ENV 間の Zenoh 受け渡し構成案

- 状態: 今後の開発の主軸となる初期検証の構成方針。詳細設計・通信契約は未確定
- 作成日: 2026-12-11
- 対象: IO_ENV と Track_ENV の1対1接続による画像フレーム・初期化情報・追跡結果の受け渡し
- 関連資料: [Zenoh データ共有 PoC の検証記録](../research/zenoh-poc-results.md)、[MOT 要件定義書](../requirements/mot-requirements.md)

> 今後の開発は、本書のIO_ENVとTrack_ENVをZenohで接続する構成を主軸に進める。初期検証の範囲と構成を示す方針であり、既存の合意済み要件やZenoh PoCの実装仕様を変更するものではない。Zenoh上の具体的なAPI、データ保持方法、通信契約は未確定。

## 目的

まずIO_ENVとTrack_ENVの間でZenohを使った画像データと追跡結果の受け渡しが成立するか検証する。ユーザー操作を伴うUIや動画シーク機能には踏み込まず、初期化情報は固定BBOXで与える。

## 構成案

IO_ENVとTrack_ENVを1対1で配置し、Zenoh上に画像領域、初期化情報領域、追跡結果領域を設ける。各コンテナは相手の処理完了を同期的に待たず、必要なタイミングで読み書きする。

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

ここでいう「共有メモリ風」は、Zenoh上のデータ領域を介して各環境が読み書きする概念上のイメージを指す。OSの共有メモリを直接利用することを意味しない。また、一方のコンテナだけが通信する構成ではなく、画像はIO_ENVからZenohへ書き込み、Track_ENVがPullし、結果はTrack_ENVから書き込み、IO_ENVが読む双方向のデータフローである。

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

## 未決事項

- 画像フレームと固定BBOXの対応付け方法
- Track_ENVが遅れた場合の画像選択（古いフレームを順に処理するか、最新へ追いつくか）
- Zenoh上のデータの保持・更新・読み取り方法と具体API
- フレーム識別子、追跡結果の対応付け、メタデータ形式
- タイムアウト、通信断、欠落時の動作
- 固定BBOXの値と入力動画上での妥当性

## 関連する既存検証との区別

[Zenohデータ共有PoC](../research/zenoh-poc-results.md)ではQuery/Queryableによる双方向Pullを検証済みである。一方、本構成案はIO_ENVとTrack_ENVの画像・初期化情報・追跡結果の流れを整理したものであり、この用途での具体的なZenoh方式や実通信の成立を示すものではない。Pub/Sub、Query/Queryable、その他の方式の採否は別途決定する。
