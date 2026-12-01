# Issue #13 実施計画

## 対象

- `src/io_env/main.py`：動画ファイルを開き、取得と表示を分離して処理。FPSに基づく表示間隔、終了キー、EOF、リソース解放、入力失敗を実装。
- `src/io_env/pyproject.toml`、`src/io_env/uv.lock`：OpenCV依存を追加してロック。
- `docker/io-env/Dockerfile`、`compose.yaml`：GUI表示に必要な実行ライブラリ、動画パス、データマウント、X Display設定を追加。
- `tests/io_env/test_main.py`：偽Capture/OpenCVを使った正常・異常・終了時のテスト。
- `README.md`：動画配置、環境変数、X Server前提、起動・終了、テスト方法を記載。

## 手順

1. 動画取得・表示・終了の責務を最小構成で実装し、ユニットテストを追加する。
2. ComposeとDockerfileに動画入力とX Window表示の環境を追加し、READMEの手順を更新する。
3. IO_ENVの既存コンテナでpytest collect-onlyとpytest -vを実行し、X Window環境で動画表示・終了を確認する。
4. 実装範囲外の検討課題は別Issueに分離する。PR作成後に自己レビューし、レビューを依頼する。

## 検証結果

Windows PowerShellではDocker CLIを検出できなかったが、WSL2の通常Ubuntu（Ubuntu-26.04）内ではDocker Engine 29.6.1とWSLgが利用可能だった。Windows側の確認結果だけでDocker未導入と判断せず、WSLの実行環境を確認する。

IO_ENVイメージのビルド、コンテナ内pytest、WSLgを使った動画表示を実施する。以後のソース・依存・テスト作業はWSL2のDocker Engine上で行い、ホスト/WSLへの開発ツール導入を避ける。