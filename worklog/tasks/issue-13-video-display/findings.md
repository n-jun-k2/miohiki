# Issue #13 調査・レビュー記録

## 現状

- IO_ENVは起動メッセージを出すだけで、OpenCV依存や動画入力処理はない。
- ComposeはIO_ENVに環境変数・データマウント・X Display設定を定義していない。
- DockerfileはPython 3.12-slimで、GUIライブラリをインストールしていない。
- READMEはIO_ENVが起動メッセージのみで終了すると記載している。
- Issue #13は単一動画ファイルの入力・表示に限定し、カメラ、保存、MOT通信、追跡処理は対象外。

## 検証環境

- Windows PowerShellからはDocker CLIを検出できなかった。WSL2の通常Ubuntu（Ubuntu-26.04）内ではDocker Engine 29.6.1を確認。
- WSLgが有効で、`DISPLAY=:0`、`/tmp/.X11-unix/X0`が利用可能。
- 既存service-aイメージのPython 3.12.16、uv 0.9.26を使い、マウントしたリポジトリの`uv.lock`を更新。
- IO_ENVイメージbuild成功。IO_ENVコンテナでpytestは14件収集、14件成功。
- WSLg実表示テストはIO_ENVコンテナ内で生成した5フレームAVIを`DISPLAY=:0`、X11ソケットマウント経由で表示し、EOF後に終了コード0。
- Windows側に一時取得されたuvバイナリは作成したTemp専用フォルダごと削除済み。Composeの一時コンテナは`--rm`で削除し、テストが作成した空の`miohiki_default`ネットワークも削除した。
## 確認済み事項・適用範囲

- WSL2/WSLgではComposeの`DISPLAY=:0`と`/tmp/.X11-unix`マウントで表示できる。その他のOSやX Server構成は未検証。
- 無効FPSは30 FPS相当の表示間隔にフォールバックする。動画のFPSが正なら`1000 / FPS` msを目標間隔として使い、読み込み・表示時間を差し引く。

## 独立レビュー

- Round 1 — Warning: `display_frames`が処理時間を無視してFPS分のwaitKeyを追加し、再生が遅くなる可能性。perf_counterで読み込み・表示時間を差し引き、残り待機を最低1msとする関数・テストを追加。Docker build、pytest、WSLg実動画表示で再検証済み。
- Round 2 — Warning: `test_run_video`が実時計の待機時間を厳密値で検証し、環境差で不安定になる可能性。FakeClockで時刻を固定し、pytest 14件を再実行して成功。最終独立再レビュー依頼中.


- Round 3 — 最終再レビュー: Criticalなし、Warningなし。FakeClock修正とpytest 14件成功を確認。
