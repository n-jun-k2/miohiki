# Issue #14 調査

## GitHub Issueの状態

2026-12-08にGitHubから再取得。

- #13: closed。動画ファイルのOpenCV取得、FPS考慮のX Window表示、終了・解放処理が完了。
- #14: open。今回のUSBカメラ入力タスク。
- #15: closed。最新フレームをプロセス内で保持・共有する基盤が完了。
- #16: open。#15の最新フレームをZenoh Query/Queryableで別コンテナに提供。USBカメラは対象外。
- #17: open。Random Walk Associationの独立調査。
- #18: closed。Zenohフレーム記録メタデータ契約。
- #19: open。#18の契約に従うIO_ENVの連続Publisher。
- #20: open。#18/#19を前提とするREC_ENV記録。
- #32/#38: 既存の状態整理記録ではPlugin/Skillの未完了確認が残る。IO_ENVとは独立。

したがって、#14は#13の動画表示経路と#15のフレームストアを再利用して実装できる。#16、#19、#20の完了を待つ必要はない。

## 現行実装

- `src/io_env/main.py`は`VIDEO_PATH`を読み、`cv2.VideoCapture(video_path)`で動画を開く。
- `display_frames()`は取得した各フレームをX Windowへ表示し、`LatestFrameStore.update()`へ保存する。
- `run_video()`はCaptureとウィンドウを`finally`で解放する。
- `compose.yaml`はリポジトリ`data/`をコンテナの`/data`へマウントするが、デバイス割当は設定していない。
- `docker/io-env/Dockerfile`は既存のPython 3.12 / OpenCV環境。新しいコンテナや特権モードを追加する必要はない。

## USB接続の既存調査

`worklog/20261125_221359_io_env_requirements.txt`に、Windowsのusbipd-winからWSL2へUSBをattachし、WSLで`lsusb`・`/dev/video*`を確認してからDockerの`--device`へ渡す案が記録されている。USBカメラ実機での動作は未確認と明記されている。接続中はWindows側アプリから当該カメラを使えない。

実装ではDockerサービスに常時デバイスを固定しない。USBデバイスのない開発環境でも既存動画経路を使えるよう、カメラ時だけ`compose.usb-camera.yaml`を追加するCompose overrideを使う。`devices`にホストとコンテナのデバイスパスをread/writeで指定し、`CAMERA_ID`で番号をそろえる。Composeの`run` CLIには任意デバイス割当のオプションがないため、Composeファイルの`devices`属性を使う。実際のデバイス番号はホスト環境で確認する。

## 設計上の適用条件

- カメラと動画ファイルで同一の表示・フレーム保存処理を使う。
- カメラ入力はOpenCVの整数camera IDを指定する。Linuxデバイスノードを確認したうえでOpenCV IDを合わせる。
- カメラ用Compose overrideの`devices`でデバイスのread/writeだけを明示し、`privileged`は追加しない。
- カメラのFPSが取得できない場合は既存の無効FPS時のフォールバックを使う。
- 物理デバイス接続・表示の成功は自動テストで代替しない。ユニットテストと実機検証を別々に記録する。

## 参照

- GitHub Issue #13: https://github.com/n-jun-k2/miohiki/issues/13
- GitHub Issue #14: https://github.com/n-jun-k2/miohiki/issues/14
- GitHub Issue #15: https://github.com/n-jun-k2/miohiki/issues/15
- GitHub Issue #16: https://github.com/n-jun-k2/miohiki/issues/16
- GitHub Issue #17: https://github.com/n-jun-k2/miohiki/issues/17
- GitHub Issue #19: https://github.com/n-jun-k2/miohiki/issues/19
- GitHub Issue #20: https://github.com/n-jun-k2/miohiki/issues/20
- `README.md`、`compose.yaml`、`src/io_env/main.py`、`src/io_env/frame_store.py`
- `worklog/20261125_221359_io_env_requirements.txt`
- `worklog/reports/20261208_issue-status-cleanup.md`
- Microsoft Learn: https://learn.microsoft.com/en-us/windows/wsl/connect-usb
- Docker Compose run: https://docs.docker.com/reference/cli/docker/compose/run/
- Docker Compose device mapping: https://docs.docker.com/reference/compose-file/container-spec/#devices
