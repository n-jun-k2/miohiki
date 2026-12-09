# Issue #14 実装・検証報告

## 結論

IO_ENVに動画/USBカメラ入力の切替を追加し、カメラと動画のどちらも既存の表示経路・`LatestFrameStore`へ接続する。USBデバイスはカメラ入力時だけCompose overrideでコンテナへ渡し、動画入力はカメラ未接続でも従来どおり利用できる。

## Issue依存関係

- #13（動画取得・表示）と#15（最新フレーム保持）は完了・クローズ済みで、#14の基盤として利用できる。
- #16は#15の最新フレームを使う別のZenoh Pull共有タスク。#14の完了を待たずに進められるが、USBカメラ対応は対象外。
- #19は#18の契約と#15に基づく連続Publisher、#20は#18/#19に基づく記録であり、#14とは別の後続経路。
- #17、#32、#38は#14と独立したオープン課題。

## 実装

- `INPUT_SOURCE=video|camera`を追加。未指定時は`video`で、従来の`VIDEO_PATH`起動を維持。
- `CAMERA_ID`を0以上の整数として検証し、OpenCV `VideoCapture(int)`へ渡す。
- 動画/カメラでCapture・FPS待機・表示・終了処理を共通化し、取得フレームを既存の`LatestFrameStore`へ保存する。
- `compose.usb-camera.yaml`で`/dev/videoN`をカメラ用起動時だけread/writeで渡す。通常のComposeにはデバイス割当を加えず、`privileged`も使わない。
- READMEに入力切替とusbipd-win、WSL2のデバイス確認、Compose override起動、切断手順を追加。

### 入力分岐のテスト容易性改善

- `resolve_input_source()`へ環境設定の正規化・入力検証を分離し、動画パスまたは整数カメラIDを返す純粋関数にした。
- `main()`は設定解決とCapture実行に分かれ、深い条件分岐を除去。設定エラーは終了コード2、Captureエラーは1として処理する。
- Capture失敗時のメッセージ生成を`get_capture_error_message()`へ分離し、入力元に応じたエラー表示を維持。
- 動画・カメラ設定の正常系と空パス・不正ID・負数・未知入力方式の6ケースを、関数単体で検証できるよう追加。
- `video`/`camera`の入力方式を`InputSource(StrEnum)`にし、環境変数名、ウィンドウ名、フレーム時間、カメラID境界、終了キー、終了コードの固定値も`StrEnum`/`IntEnum`へ集約。
- `.codex/guidelines/coding-standards.md`を更新し、マジックナンバーと名前付き固定値を列挙体で定義する規則を必須化。

## 検証

- WSL2 Ubuntu 26.04のDocker Engineで`io-env`をビルド成功。
- pytestの収集: リファクタリング・Enum適用後34件。
- pytest実行: 34件すべて成功（Python 3.12.16、pytest 8.4.2）。既存の動画・カメラ動作に加え、入力設定解決の6ケースを含む。
- `docker compose ... -f compose.usb-camera.yaml config`でdevice mappingが`/dev/video0`から同一パスへread/writeとして解決され、入力設定がcameraになることを確認。
- `git -c core.whitespace=cr-at-eol diff --check`成功。

## PR

- [PR #44](https://github.com/n-jun-k2/miohiki/pull/44) を作成。base `main`（`a303532b9a93e42386c2fd6355c0adeb2709a6a9`）、head `feature/14-usb-camera`（確認時HEAD `431d1a43026ae0dc2c29f043cc5baba5c3d65e40`）。
- PRはopen、mergeable。確認時HEADのGitHub Actions `PR diff check`（run 45）はsuccess。
- Issue #14のDone Whenは6項目達成、実機確認のみ未達。Issue本文のチェックを同期し、実機完了前に閉じないようPRでは`Refs #14`を使用。
- PRの最終レビューとマージは人間に委ねる。

## 実機検証の制約

- Windowsの`usbipd list`はUSB一覧を表示した後、Service Control Managerへのアクセス拒否で終了した。表示された機器名にカメラとは確認できるものはなかった。
- WSL2 `Ubuntu-26.04`で`/dev/video*`は見つからず、`lsusb`は未導入だった。
- USBカメラを特定できず、WSL attach、Dockerへの実機割当、映像取得、X Window表示、detachは実施していない。実機のDone Whenは未達。環境へのツール追加や機器接続状態の変更はしていない。
- 再開には対象USBカメラを接続し、WindowsでBUSIDを特定後、ユーザーが承認した状態でusbipd bind/attachし、WSLの`/dev/videoN`とDocker Engineからの可視性を確認する必要がある。

## 未完了

- 実機USBカメラを用いた接続・映像取得・X Window表示・切断の確認。

## 独立レビュー

初回レビューでCriticalなし。READMEにカメラ表示の終了操作が不足、`lsusb`が必須手順に見えるとのWarning 2件を受領し、`q`終了と`usbipd detach`の順序を明記、`lsusb`を任意診断へ変更した。独立した再レビューで2件とも解消、新たな指摘なしを確認。今回の入力設定リファクタリングも独立レビューでCritical/Warningなし。Compose overrideのread/write制限、video既定、Camera IDと共通Capture経路に指摘なし。実機未検証は継続。
