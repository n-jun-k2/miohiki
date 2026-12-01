# 単体テスト方針

ユーザー指示に基づく方針。実装・テスト・レビュー担当は全サービスでこの方針を参照する。

- サービス固有の単体テストはプロジェクトルートの `tests/{サービス名}/` に配置し、`src/` はアプリケーションコードとサービス固有の依存管理に限定する。不要な階層は作らない。複数サービスの共通テストは `tests/common/` に配置する。

- 各サービスの既存コンテナ内で uv により `pytest` を用いてテストする。依存は各サービスの `dev` グループと `uv.lock` で管理し、仮想環境は作成しない。テスト専用コンテナや Compose 構成は作らない。
- Docker EngineはWSL2の通常のUbuntuから利用する。Python、uv、pytest等の開発用依存をWindowsホストやWSL Ubuntuに追加せず、システム設定変更や一時生成物の残置も避ける。Docker外への変更が必要なら事前にユーザー承認を得る。Dockerが利用できない場合はホスト実行へフォールバックしない。
- 自作 Python の単体テストは `pytest` の関数ベースを原則とし、`unittest.TestCase` は使用しない。`pytest.mark.parametrize` のデコレーターの外に `cases` コレクションを定義し、入力値・期待値・必要な条件を含める。第三者のテストは変更対象外とする。
- `pytest.mark.parametrize` の最初の引数名は `case` とする。各ケースの `case` 値は日本語で、その値を pytest のテスト ID にも使用する。
- テスト関数の引数と戻り値に型注釈を付け、必要に応じて assert のメッセージに `case` を含める。
- ルートの `pytest.ini` で `disable_test_id_escaping_and_forfeit_all_rights_to_community_support = True` を設定し、日本語のテスト ID を表示する。
- 要件・設計に対応した正常系・異常系・境界を、変更のリスクに応じて検証する。未実施や環境制約は報告する。
- テストを対応するサービスの既存コンテナで実行し、共通テストは service-a と service-b の両方で実行する。`pytest --collect-only` と `pytest -v` による日本語 ID および結果を確認する。環境固有の対象がある場合は適用範囲と理由を明記する。

既存コンテナでの実行方法は [README.md](../README.md) を参照する。
