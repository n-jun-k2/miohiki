# Issue #14 独立レビュー

## 対象

`src/io_env/main.py`、`tests/io_env/test_main.py`、`compose.yaml`、`compose.usb-camera.yaml`、`README.md`、Issue #14タスク記録。

## 初回レビュー

- Critical: なし。
- Warning: 2件。
  1. READMEの終了説明が動画に限られ、カメラ表示で`q`を押してCaptureを解放してからusbipdをdetachする順が不明確。
  2. READMEのWSL確認で`lsusb`が必須に見えるが、このUbuntuにはなく、USB接続を確認する追加ツールに依存する。
- 指摘なし: `VideoCapture`共通経路と`finally`解放、動画既定の維持、カメラID検証、Compose overrideの`:rw`限定、特権モード不使用。

## 対応と再レビュー

- Warning 1: READMEにカメラ画面で`q`終了、Capture解放後にPowerShellでdetachする順を追記。
- Warning 2: `lsusb`を任意診断とし、必須確認を`/dev/videoN`に変更。
- 独立再レビュー: 両Warningの解消を確認。追加指摘なし。

## 未解決・未検証

- Critical/Warning: なし。
- USBカメラ実機を使ったWSL attach、Docker device mapping、映像取得、X Window表示、detachは機器不在のため未検証。Issueの実機Done Whenは未達。

## 入力設定リファクタリングの独立レビュー（2026-12-09）

対象: `src/io_env/main.py`、`tests/io_env/test_main.py`。

- Critical: なし。
- Warning: なし。
- Info: `run_capture()`は文字列/整数で入力種別を判定する。呼び出し側の`run_video()`と`run_camera()`がそれぞれ型を限定して渡し、入力設定は`resolve_input_source()`で検証されるため現状問題なし。
- 判定: `resolve_input_source()`の副作用分離、`main()`の浅いエラー処理、入力元別エラーメッセージ、6件のパラメータケースは単体テスト方針に適合。最終の軽微な整理も再確認し、Critical/Warningなし。
- 検証: Docker内pytest収集34件、実行34件成功。

## 列挙体適用とコーディング規約変更の独立レビュー（2026-12-09）

対象: `src/io_env/main.py`、`tests/io_env/test_main.py`、`.codex/guidelines/coding-standards.md`。

- Enum適用と規約変更に関するCritical: なし。
- 変更後テストを再実行するまで検証時点が曖昧というWarningを受領。その後Enum適用後のイメージを再ビルドし、pytest収集34件・実行34件すべて成功。`worklog.txt`に最新検証を追記。
- StrEnum/IntEnum利用とresolver/終了コードの型は問題なし。
