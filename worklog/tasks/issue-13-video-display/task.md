# IO_ENV で動画ファイルを取得して X Window に表示する

Issue: https://github.com/n-jun-k2/miohiki/issues/13

取得・同期日時: 2026-12-01 17:15:04 JST

## Goal

IO_ENV で OpenCV を使って動画ファイルから映像を取得し、動画の FPS を考慮して X Window に表示する。動画ファイルのパスは Compose の環境変数で指定する。

## Context Pointers

- `compose.yaml`：IO_ENV のサービス、環境変数、マウント設定。
- `src/io_env/`、`docker/io-env/Dockerfile`：IO_ENV の実装、依存関係、既存 Docker 構成。
- `README.md` の「WSL2 Docker Engineを使った開発」「IO_ENV の起動とテスト」：開発環境と現在の起動・テスト手順。
- `../../../docs/requirements/mot-project-overview.md`：IO_ENV の現行方針。
- `AGENTS.md`、`.codex/guidelines/coding-standards.md`、`../../../.codex/guidelines/unit-test-policy.md`：共通規約、コーディング規約、単体テスト方針。
- [Issue #7](https://github.com/n-jun-k2/miohiki/issues/7)：既存の IO_ENV 基盤整備。

## Constraints

- 入力は動画ファイルに限定し、パスを `compose.yaml` の環境変数で指定する。
- リポジトリの `data/` を IO_ENV に読み書き可能な状態でマウントする。
- 動画終了時は正常終了し、入力を開けない場合はエラーを出力して異常終了する。終了操作時に VideoCapture と表示ウィンドウを解放する。
- 後続のカメラ対応で取得・表示処理を再利用できるよう責務の分離を考慮する。カメラ対応を想定した入力方式の切り替え機構や不要な抽象化は実装しない。
- カメラ入力、映像の保存、MOT_ENV との通信、追跡処理は対象外。
- 開発・依存解決・ロック更新・ビルド・テスト・動作確認は、WSL2上のDocker Engineで起動するDockerコンテナ内で行う。WSL UbuntuはDocker CLI/Engineの操作だけに使い、WindowsホストやWSL環境へ開発ツールを導入したり、システム設定を変更したり、一時生成物を残したりしない。Docker外への変更が必要な場合は事前にユーザー承認を得る。Dockerが利用できない場合はホスト環境へ切り替えず停止する。

## Done When

- [x] Compose の環境変数で指定した動画ファイルを OpenCV で取得し、動画の FPS を考慮して X Window に表示できる。
- [x] `data/` が IO_ENV コンテナから読み書き可能である。
- [x] 動画終了時に正常終了し、入力を開けない場合にエラーを出力して異常終了する。
- [x] 終了操作時に VideoCapture と表示ウィンドウが解放される。
- [x] 動画入力、終了および異常時の処理について単体テストが成功する。
- [x] X Window 環境で動画の取得・表示・終了操作を動作確認し、環境と結果を記録する。
- [x] README にWSL2 Docker Engineを使う開発方針と、環境変数、動画の配置・指定例、マウント、X Window の前提、起動・終了方法を記載する。
- [x] 後続のカメラ対応を考慮し、映像取得と表示の責務が整理されている。
