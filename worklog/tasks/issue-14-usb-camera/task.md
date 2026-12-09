# IO_ENV で USB カメラの映像を取得して表示する

Issue: https://github.com/n-jun-k2/miohiki/issues/14

取得・同期日時: 2026-12-08 21:28 JST（Done WhenをGitHub Issueへ同期）

## Goal

IO_ENV で OpenCV を使って USB カメラの映像を取得・表示し、カメラと動画ファイルの入力方式を切り替えられるようにする。WSL 2 上の Docker で USB カメラを接続・割り当て・切断する手順を整備する。

## Context Pointers

- [Issue #13](https://github.com/n-jun-k2/miohiki/issues/13)：先行する動画取得・表示処理。本タスクはその実装に依存する。
- `compose.yaml`、`src/io_env/`、`README.md`：IO_ENV の設定、映像取得・表示処理、利用手順。
- `worklog/20261125_221359_io_env_requirements.txt`：usbipd-win、WSL、Docker への USB カメラ割り当ての調査記録。
- `worklog/discussions/20261125-221359-io-env-requirements/conclusion.md`：手順書作成依頼と実機未検証の記録。
- `AGENTS.md`、`.codex/guidelines/coding-standards.md`、`.codex/guidelines/unit-test-policy.md`、`.codex/guidelines/git-workflow.md`：共通規約、コーディング規約、単体テスト方針と PR 手順。

## Constraints

- Issue #13 の実装を前提とし、取得・表示処理を再利用する。
- カメラ ID を指定可能にし、カメラと動画ファイルの入力方式を切り替えられるようにする。カメラ未接続でも既存の動画ファイル入力を利用できる構成とする。
- 不必要な特権コンテナ設定を追加しない。
- usbipd-win による Windows から WSL 2 への接続、Docker へのデバイス割り当て、接続解除の手順を整備する。既存調査は実機未検証であることを踏まえる。
- 実機検証ができない場合も、実装・単体テスト・独立レビュー・PR 作成まで進める。ただし、実機検証の完了条件は未達とし、未検証であることを明記する。
- 映像の保存、MOT_ENV との通信、追跡処理は対象外。

## Done When

- [x] カメラ ID を指定し、カメラ入力と動画ファイル入力を切り替えられる。
- [x] カメラ未接続の環境でも動画ファイル入力を利用できる。
- [x] Windows から WSL 2 への USB カメラ接続、Linux 側でのデバイス確認、Docker への割り当て、切断までの手順が記載されている。
- [x] カメラ入力に関する単体テストと動画ファイル入力への影響確認が成功する。
- [ ] 対象の USB カメラと実行環境で接続・映像取得・X Window 表示・切断を検証し、環境と結果を記録する。
- [x] README にカメラ ID と入力方式の指定、デバイス割り当て、起動・終了方法を記載する。
- [x] 独立レビューを実施し、結果と対応を記録する。
