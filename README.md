# miohiki

複数のDetection結果やSOTを元に、なるべく依存を減らしたMOT開発。

## ディレクトリ構成

主要なファイルとディレクトリは次のとおりです。

```text
.
├── compose.yaml                  # サービス A・B の Compose 設定
├── compose.rdma.yaml             # RDMA デバイスを使う場合の追加設定
├── docker/
│   ├── service-a/Dockerfile      # Python 3.12 のイメージ
│   └── service-b/Dockerfile      # Python 3.9 のイメージ
├── src/
│   ├── common/                   # 両サービスで使うコード
│   ├── service_a/                # A のコードと uv の依存定義・ロック
│   └── service_b/                # B のコードと uv の依存定義・ロック
├── data/                         # 検証データ（各コンテナの /data）
│   ├── HD/                       # HD のフレーム画像
│   ├── FHD/                      # FHD のフレーム画像
│   └── QHD/                      # QHD のフレーム画像
├── docs/                         # 要件や検証方針
├── agent_log/                    # 要件・方針などの検討記録
├── worklog/                      # 議論や作業のログ
├── prompts/                      # ワークフロー設定用の依頼文
├── .agents/                      # Agent と Skill の設定
├── .codex/                       # Codex のガイドラインなど
└── AGENTS.md                     # プロジェクト共通の作業ルール
```

`data/` は各自が用意する検証データです。

## Docker の動作確認

ルートの `compose.yaml` と `docker/` に、独立した Python サービス A・B を起動する最小構成があります。Docker Engine と Docker Compose が必要です。リポジトリのルートで実行してください。

```bash
docker compose -p miohiki-ab-demo up --build -d
docker compose -p miohiki-ab-demo ps
docker compose -p miohiki-ab-demo logs
docker compose -p miohiki-ab-demo down
```

両サービスは起動メッセージを出して待機します。現段階では RDMA やサービス間のデータ通信は実装していません。

`docker/service-a/` と `docker/service-b/` に各イメージの設定、`src/service_a/` と `src/service_b/` に各サービスのコード、`src/common/` に共通コードを置きます。各イメージのビルド時に、それぞれのサービスと共通コードをコピーします。

検証用の `data/` は各コンテナの `/data` に読み書き可能な状態でマウントされます。起動前に `data/` を用意してください。例えば HD の画像は `/data/HD/frame_001.png` から参照できます。このマウントは検証データの参照用であり、サービス間通信には使用しません。

各サービスは `src/service_a/`、`src/service_b/` にそれぞれ `pyproject.toml` と `uv.lock` を持ち、uv で依存を個別に管理します。Docker ビルドではロックファイルを検証して依存をシステム Python にインストールし、仮想環境は作成しません。サービス A は Python 3.12、サービス B は Python 3.9 を使用します。Python バージョンを変更する場合は各 Dockerfile と `requires-python` を整合させ、`uv.lock` も更新してください。共通コードは両方の Python バージョンに対応させてください。Python 3.9 はサポート終了済みのため、旧環境との互換性検証用です。

各イメージに `UV_SYSTEM_PYTHON=1` と `UV_PROJECT_ENVIRONMENT=/usr/local` を設定し、uv の pip 操作とプロジェクト操作の両方でコンテナ内のシステム Python を対象にします。`uv sync` は対象環境の不要なパッケージを削除するため、実行時は注意してください。また `uv add` などコンテナ内で行った変更は、ソースをマウントしていない限りホストには保存されません。

依存を追加する場合は、ホストに uv 0.9.26 を用意し、例えばサービス A に対して次を実行します（`<package>` をパッケージ名に置き換えます）。`--no-sync` によりホストにも仮想環境を作成しません。変更した `pyproject.toml` と `uv.lock` を一緒に管理し、イメージを再ビルドしてください。

```bash
uv add --project src/service_a --no-sync <package>
docker compose -p miohiki-ab-demo up --build -d
```

### RDMA の利用準備

各イメージに `libibverbs`、`librdmacm`、プロバイダー、開発ヘッダーおよび診断ツールを導入しています。Python 標準の `ctypes` から共有ライブラリを読み込めます。Python 用の高水準バインディング（pyverbs）や RDMA 通信処理はまだ導入していません。

RDMA 対応の Linux ホストでドライバーとデバイスを用意し、`/dev/infiniband/uverbs0` および `/dev/infiniband/rdma_cm` が利用可能な場合、以下の追加設定で両コンテナに割り当てます。デバイス番号が異なる場合は `RDMA_UVERBS_DEVICE` を設定してください。

```bash
docker compose -p miohiki-ab-demo -f compose.yaml -f compose.rdma.yaml up --build -d
docker compose -p miohiki-ab-demo -f compose.yaml -f compose.rdma.yaml exec service-a ibv_devices
docker compose -p miohiki-ab-demo -f compose.yaml -f compose.rdma.yaml exec service-b ibv_devices
```

`compose.rdma.yaml` は memlock の上限を解除します。デバイス権限、ホストの RDMA ドライバー、ネットワークと RDMA CM の設定は別途必要です。RXE やコンテナのネットワーク名前空間との組み合わせは環境依存であり、デバイスを渡すだけで通信できるとは限りません。現在の WSL 環境では RDMA デバイスを確認できておらず、通信は未検証です。

## 索引

- [ディレクトリ構成](#ディレクトリ構成)：主要なファイルと役割
- [Codex での進め方](#codex-での進め方)：要件整理、技術調査、設計、開発の依頼例
- [記録と成果物](#記録と成果物)：議論記録と承認済み文書の保存先
- [共通の作業ルール](AGENTS.md)：作業方針とエージェント間のログ管理
- [Git・ブランチ・PR のルール](.codex/guidelines/git-workflow.md)：ブランチ命名、コミット、レビュー、PR の運用
- [ブランチ作成の手順](.agents/skills/wf-branch/SKILL.md)：作業ブランチの準備と確認事項
- [RDMA Pull の検証方針](docs/rdma-pull-validation-policy.md)：サービス A・B 間の画像取得と検証段階
- [現在の要件と検討事項](agent_log/requirements.md)：合意済み方針、提案、未決事項
- [検討記録の一覧](agent_log/README.md)：要件・設計・開発運用に関する文書
- [マルチエージェントの使い方](agent_log/multi-agent-workflow.md)：Skill、専門 Agent、検証済み範囲

要件の整理と検討環境については [agent_log](agent_log/README.md) を参照してください。

開発作業での Agent の役割と委譲方法は [開発段階の方針](agent_log/development-agent-policy.md) を参照してください。実装担当には実行環境で利用可能な汎用 `worker` を使います。

開発全体は `$flow-development`、各工程は `$wf-plan`、`$wf-implement`、`$wf-test`、`$wf-verify`、`$wf-review` を利用できます。設計には既存の `$flow-design` を使います。Skill の発見は実行環境に依存し、追加後は新しい Codex セッションが必要な場合があります。

Issue、ブランチ、PR の手順は `$wf-issue`、`$wf-branch`、`$wf-pr` を利用し、Git 操作の詳細は [Git ワークフロー](.codex/guidelines/git-workflow.md) を参照してください。PR 作成前の独立レビューに加え、作成後に差分・本文・CI などを自己レビューします。PR の最終承認とマージは人間が行います。

新しい作業では `main` に切り替えて `git pull --ff-only` で最新化し、そこから作業ブランチを作ります。先に変更した場合は対象を確認して stash に退避し、ブランチ作成後に復元・確認します。既存の変更や stash は保全します。

## Codex での進め方

リポジトリのルートで Codex を起動し、次のように Skill 名と議題を入力します。例の議題や成果物は必要なものに置き換えてください。

```bash
cd /path/to/miohiki
codex
```

### 要件を整理する

`flow-requirements` は、目的・利用者・対象範囲・機能・受け入れ条件を整理し、専門 Agent にレビューを依頼します。未決定事項はユーザーと確認し、承認前の提案は合意済み要件と区別します。

```text
$flow-requirements
IO_ENV について、映像取得・表示・保存の要件を整理してください。
カメラは1台以上、Linux コンテナで OpenCV を使います。
```

既存の Markdown ファイルを議題として渡すこともできます。承認済みの方針は [現在の要件と検討事項](agent_log/requirements.md) にまとめています。

### 技術を調査・議論する

`flow-discussion` は、指定した技術や選択肢について専門 Agent が独立検討し、相互レビューと再検討を行います。外部資料を使う場合は、出典と適用条件を確認します。

```text
$flow-discussion
複数カメラのフレームを IO_ENV から MOT_ENV に渡す方法を調査し、
通信量、遅延、依存関係、障害時の扱いを比較してください。
```

結論は検討材料です。性能や適用可否は、対象環境での検証とユーザーの判断を経て決めます。

### 承認済み要件から設計する

`flow-design` は、承認済み要件を基に責務やインターフェース、代替案と障害時の扱いを検討します。設計に必要な要件が未承認の場合は、前提と未決事項として扱います。

```text
$flow-design
docs/requirements/sot-detection-evaluation.md を基に、
MOT 中核と SOT 実行環境の責務とインターフェースを設計してください。
```

### 計画から実装・レビューまで進める

`flow-development` は、承認済み要件の確認から設計・実装計画・Issue・実装・検証・独立レビュー・PR までを扱います。設計と計画・Issue 案は承認を確認し、承認済みの範囲で進めます。

```text
$flow-development
承認済み要件と設計を基に、IO_ENV の映像取得機能を開発してください。
まず対象範囲、実装計画、Issue 案を提示してください。
```

この例を実行するには、対象機能の要件と設計が承認されている必要があります。未承認の場合は、先に要件や設計を整理します。Issue 作成・push・PR 作成には対象リポジトリの権限と、その操作を含む承認が必要です。最終的な PR 承認とマージは人間が行います。

### 個別の工程を依頼する

必要な工程だけを取り出して依頼することもできます。各 Skill は対象となる要件・設計・計画や、その承認状態を確認します。

```text
$wf-plan 承認済み設計を基に、IO_ENV 実装のタスクと完了条件を作成してください。
$wf-test 承認済み仕様を基に、映像保存のテストケースを整理してください。
$wf-verify この変更に必要なテストを実行し、未検証事項も報告してください。
$wf-review この変更を要件・設計・テストの観点から独立レビューしてください。
$wf-issue 承認済み計画に対応する既存 Issue を調査し、起票案を作ってください。
```

実装、ブランチ、PR の工程には、それぞれ `$wf-implement`、`$wf-branch`、`$wf-pr` を使います。

### 調査や進捗を報告する

`wf-report` は、必要な調査・議論・実験・進捗を、読み手に合わせて報告書に整理します。すべての作業で報告書を作るわけではありません。

```text
$wf-report
IO_ENV の検討記録を読み、決定事項と未決事項を報告書にまとめてください。
```

報告書は `worklog/reports/` に保存します。会話・議論のログや承認済み仕様とは区別し、事実と提案、実測と期待、未検証事項を明示します。

権限・認証などで操作が失敗した場合は、実施済みの内容とともに、状況に合った手動コマンド・確認方法・再開点を案内します。

## 記録と成果物

- `worklog/`：ユーザーと Agent のやり取りや議論の記録。専門 Agent による議論の成果物は `worklog/discussions/` に保存します。
- `worklog/reports/`：調査、技術判断、実験結果や進捗の報告書。`data/output/` は実験の生データ・生成物に使います。
- `agent_log/`：現在の方針、提案、未決事項の索引。
- `docs/requirements/`：承認済み要件。承認済み設計・判断・実装計画は必要に応じて `docs/architecture/`、`docs/decisions/`、`docs/plans/` に記録します。

詳しい手順と、実際に検証済みの範囲は [マルチエージェントの検討環境](agent_log/multi-agent-workflow.md) を参照してください。
