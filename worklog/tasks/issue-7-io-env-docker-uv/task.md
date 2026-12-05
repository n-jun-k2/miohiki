# IO_ENVのDocker・uv環境とPythonエントリーポイントを整備する


Issue: https://github.com/n-jun-k2/miohiki/issues/7
同期日時: 2026-11-29 07:43:37 UTC

## Goal

IO_ENVを独立したDockerコンテナとして起動できるよう、uvによる依存管理、Pythonエントリーポイントおよび単体テスト環境を整備する。

今後のIO_ENVの機能実装と検証を、既存の開発規約に従って進められる基盤を構築する。

## Context Pointers

- `../../../docs/requirements/mot-project-overview.md`：IO_ENVの現行方針、段階的な開発順序、合意済み要件および未決事項。
- `docker/service-a/Dockerfile`：既存のDocker環境の構成例。
- `src/service_a/pyproject.toml`：既存のuv依存管理の構成例。
- `src/service_a/uv.lock`：既存の依存ロックファイル。
- `compose.yaml`：既存サービスの起動構成。
- `README.md`：環境構成と利用方法。
- `AGENTS.md`：プロジェクト共通の開発規約。
- `../../../.codex/guidelines/unit-test-policy.md`：単体テスト方針。
- `.codex/guidelines/coding-standards.md`：既存のコーディング・設計規約。
- [Issue #5](https://github.com/n-jun-k2/miohiki/issues/5)：初期要件整理。

## Constraints

### 対象範囲

- 1デバイスにつき1 IO_ENVという合意済みの方針に従う。
- 今回は実行環境、依存管理、エントリーポイント、単体テスト環境の整備に限定する。
- 映像取得・表示・保存、MOT_ENVとの通信、追跡処理は対象外とする。
- 未確定の通信契約、実機仕様、カメラ・GUIの対応方針を独断で確定しない。

### Docker環境

- 既存のDocker構成を尊重する。
- IO_ENV用のDockerfileを作成する。
- 既存のcompose.yamlにIO_ENVのサービス定義を追加する。
- compose.dev.yamlなどの開発専用Composeファイルを新規作成しない。
- テスト専用コンテナを作成しない。
- 既存サービスの構成や責務を不要に変更しない。
- Pythonバージョンとベースイメージは、既存構成および合意済み要件との互換性を確認して決定する。

### 依存管理

- Pythonの依存管理にはuvを使用する。
- pyproject.tomlとuv.lockで依存関係を管理する。
- pytestなどの開発用ライブラリはdependency-groups.devで管理する。
- 既存のIO_ENV用コンテナ内で開発用依存関係を利用できるようにする。
- 現時点で不要なライブラリは追加しない。

### テスト環境

- サービス固有のテストはプロジェクトルートの `tests/{サービス名}/` に配置し、`src/` には置かない。不要なサブディレクトリを作らない。
- 複数サービスで使う共通テストは `tests/common/` に配置する。
- 共通の配置規約を `../../../.codex/guidelines/unit-test-policy.md` に定め、実装・テスト・レビュー担当の参照と整合させる。

- 単体テストにはpytestを使用する。
- 既存の単体テスト方針に従う。
- pytest.iniを定義し、以下の設定を有効にする。

  `disable_test_id_escaping_and_forfeit_all_rights_to_community_support = True`

- 単体テストを作成する場合は、pytest.mark.parametrizeを使用し、第一パラメータをcaseとする。
- テストケースのコレクションは別途定義し、日本語のケース名を使用する。
- IO_ENVのコンテナ内でテストを実行できる構成とする。

### 設計・実装

- 既存のコーディング・設計規約に従う。
- 必要最小限のディレクトリ、ファイル、関数で構成する。
- エントリーポイントは起動確認に必要な最小限の実装とする。
- 将来の機能実装を想定した不要なクラス、抽象化、インターフェースを作成しない。

### 開発運用

- Issue作成後は既存のタスク実行ワークフローに従う。
- 承認された範囲内で実装、検証、独立レビュー、PR作成まで進める。
- PRの最終承認・マージは人間が行う。

## Done When

- [x] IO_ENV用のDockerfileが作成されている。
- [x] 既存のcompose.yamlにIO_ENVが定義され、構文検証に成功している。
- [x] IO_ENV用のDockerイメージをビルドできる。
- [x] src/配下にIO_ENV用のPythonプロジェクトが用意されている。
- [x] pyproject.tomlとuv.lockによる依存管理ができている。
- [x] ロックファイルに基づく依存同期が成功している。
- [x] PythonエントリーポイントをIO_ENVのコンテナ内から実行できる。
- [x] pytestがuvの開発用依存関係として管理されている。
- [x] IO_ENVのコンテナ内でpytestを実行できる。
- [x] 日本語のテストケース名がエスケープされずに表示されることを確認している。
- [x] READMEにビルド、起動、テスト実行方法が記載されている。
- [x] 既存サービスに意図しない影響を与えていないことを確認している。
- [x] 検証結果と未検証事項をタスクのworklogに記録している。
- [x] 独立レビューが完了している。

### 追加の完了条件（承認済み配置変更）

- [x] IO_ENV の単体テストを `tests/io_env/` に移し、`src/io_env/tests/` に重複がない。
- [x] 既存 IO_ENV コンテナ内で移動後の pytest を実行し、日本語 ID と parametrize 規約を維持する。
- [x] README の実行手順と単体テスト方針を更新し、Agent・Skill 等との整合を確認する。
- [x] 配置変更後の再検証と独立レビューが完了している。
- [x] 共通テストを `tests/common/` に配置し、対応する実行手順と単体テスト方針を更新して、A・B 両コンテナで再検証する。
