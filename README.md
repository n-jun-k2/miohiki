# miohiki

複数のDetection結果やSOTを元に、なるべく依存を減らしたMOT開発。

## ディレクトリ構成

主要なファイルとディレクトリは次のとおりです。

```text
.
├── compose.yaml                  # IO_ENV・サービス A・B の Compose 設定
├── docker/
│   ├── io-env/Dockerfile         # IO_ENV のイメージ
│   ├── service-a/Dockerfile      # Python 3.12 のイメージ
│   └── service-b/Dockerfile      # Python 3.9 のイメージ
├── src/
│   ├── common/                   # 両サービスで使うコード
│   ├── io_env/                   # IO_ENV のコードと uv 依存定義
│   ├── service_a/                # A のコードと uv の依存定義・ロック
│   └── service_b/                # B のコードと uv の依存定義・ロック
├── tests/                        # 単体テスト（common/ は共通、io_env/ は IO_ENV 用）
├── data/                         # 各イメージにコピーする検証データ
│   ├── HD/                       # HD のフレーム画像
│   ├── FHD/                      # FHD のフレーム画像
│   └── QHD/                      # QHD のフレーム画像
├── docs/                         # 要件・設計・調査の正本
├── .codex/guidelines/            # Agent/Codex の現行運用規則
├── worklog/                      # 議論や作業のログ
├── prompts/                      # ワークフロー設定用の依頼文
├── .agents/                      # Agent と Skill の設定
├── .codex/                       # Codex のガイドラインなど
└── AGENTS.md                     # プロジェクト共通の作業ルール
```

`data/` は各自が用意する検証データです。

## WSL2 Docker Engineを使った開発

開発は通常のWSL2 UbuntuからDocker Engineを操作し、アプリケーションの実行、依存解決、ロック更新、ビルド、テスト、動作確認はDockerコンテナ内で行います。WSL UbuntuはDocker CLI/Engineの操作だけに使います。WindowsホストやWSL Ubuntuへの開発ツール導入、システム設定変更、一時生成物の残置は行いません。Docker外への変更が必要な場合は事前に承認を得てください。Dockerが利用できない場合はホスト環境へ切り替えず停止します。

Windows上のリポジトリをWSLから使う場合は、WSL内で `/mnt/d/miohiki` のようなマウント先へ移動してComposeを実行します。Composeのビルドと `run --rm` を使い、開発用コンテナは終了時に破棄します。

```bash
cd /mnt/d/miohiki
docker compose build io-env
docker compose run --rm io-env python --version
```

## IO_ENV の起動とテスト

Docker Engine、Docker Compose、およびホスト側で接続可能なX Serverが必要です。動画入力では動画ファイルも必要です。動画を `data/` 以下に置き、IO_ENVから見えるパスを `VIDEO_PATH` に指定します。既定値は `/data/video.mp4` です。Composeはリポジトリの `data/` を `/data` に読み書き可能でマウントします。

WSL2ではWSLgが提供するX11を使います。ComposeはWSLの `/tmp/.X11-unix` をコンテナにマウントし、`DISPLAY` の既定値を `:0` にします。WSLgが有効な通常のUbuntuではWindows側へX Serverを追加インストールする必要はありません。別のX Serverを使う場合は、コンテナから到達できる表示先を `DISPLAY` に設定してください。

動画を再生するにはリポジトリのルートで実行します。動画のFPSに合わせてフレームを表示し、動画末尾で正常終了します。ウィンドウで `q` を押すと再生を終了します。動画を開けない場合はエラーを出して終了コード1、`VIDEO_PATH` が空の場合は終了コード2で終了します。

```bash
docker compose build io-env
docker compose run --rm -e VIDEO_PATH=/data/videos/sample.mp4 io-env
docker compose run --rm -v "$PWD/tests/io_env:/tests/io_env:ro" io-env python -m pytest -c /app/pytest.ini /tests/io_env --collect-only -q
docker compose run --rm -v "$PWD/tests/io_env:/tests/io_env:ro" io-env python -m pytest -c /app/pytest.ini /tests/io_env -v
```

### USBカメラ入力

`INPUT_SOURCE` は `video`（既定）または `camera` を選びます。カメラ入力では `CAMERA_ID` にOpenCVのカメラ番号を指定します。通常の動画入力はカメラ用Compose設定を読み込まないため、カメラが接続されていなくても従来どおり利用できます。

WSL 2へUSBカメラを接続するには、Windowsにusbipd-winを用意します。未導入の場合は[Microsoft Learnの導入手順](https://learn.microsoft.com/en-us/windows/wsl/connect-usb#install-usbipd-win)を参照してください。管理者PowerShellで対象機器のBUSIDを確認して共有（bind）します。WSLディストリビューションを起動しておき、通常のPowerShellからWSLへattachします。BUSIDは環境に表示された値へ置き換えてください。

```powershell
usbipd list
usbipd bind --busid <BUSID>
usbipd attach --wsl --busid <BUSID>
```

WSL UbuntuでLinuxのビデオデバイスノードを確認します。`lsusb`は任意の追加診断で、必須ツールではありません。

```bash
ls -l /dev/video*
```

Docker Engineからその`/dev/videoN`が見えることを確認してから、リポジトリのルートでカメラ用Compose overrideを使います。`CAMERA_ID`はLinuxのデバイス番号Nに合わせます。例では`/dev/video0`をコンテナにも同じパスで割り当て、OpenCV camera ID `0`で開きます。

```bash
INPUT_SOURCE=camera CAMERA_ID=0 docker compose -f compose.yaml -f compose.usb-camera.yaml run --rm io-env
```

別のデバイス番号を使う場合は例の`0`をその番号に変更します。ウィンドウで`q`を押してIO_ENVを終了しCaptureを解放してから、WindowsのPowerShellでUSB機器を切断します。

```powershell
usbipd detach --busid <BUSID>
```

USB機器をWSLへattachしている間、その機器はWindows側アプリから利用できません。Linuxカーネルや機器のドライバーが映像デバイスを作成しない場合はOpenCVから取得できません。また、Docker Engineの実行環境から同じデバイスノードへアクセスできない構成では、このCompose設定でカメラを開けません。接続手順は[MicrosoftのWSL USBガイド](https://learn.microsoft.com/en-us/windows/wsl/connect-usb)、Composeのデバイス指定は[Docker Composeのdevices仕様](https://docs.docker.com/reference/compose-file/container-spec/#devices)に基づきます。

動画・カメラの表示中にウィンドウで `q` を押すとCaptureとウィンドウを解放して終了します。IO_ENVはPython 3.12とuvを使用し、`src/io_env/pyproject.toml` と `uv.lock` の依存をコンテナのシステムPythonに同期します。pytestの日本語ケース名はルートの `pytest.ini` で表示を設定しています。

読み込んだ最新フレームは `io_env.frame_store.LatestFrameStore` に1枚保持します。呼び出し側が作成した同じストアを `main(frame_store)`、`run_video(video_path, frame_store)` または `run_camera(camera_id, frame_store)` とフレーム利用側で共有してください。動画・カメラの取得を別スレッドで実行し、フレーム利用側から `get_latest()` を呼ぶことができます。初回取得前は `None`、取得後は保持画像を変更しない独立コピーを返します。

### IO_ENV画像を別コンテナで表示する

`io-env` はCapture画像をZenohで配信し、`io-env-viewer` が別コンテナで受信・表示します。BBOX/Track IDの描画処理は現行IO_ENVにないため、metadataは `overlay_profile: raw` です。

```bash
docker compose up --build io-env io-env-viewer
```

別の動画やカメラを使う場合は、環境変数を指定して起動します。

```bash
VIDEO_PATH=/data/videos/sample.mp4 docker compose up --build io-env io-env-viewer
INPUT_SOURCE=camera CAMERA_ID=0 docker compose up --build io-env io-env-viewer
```

### IO_ENV連続フレームPublisher

`io_env.annotated_publisher.AnnotatedFramePublisher` は、BBOXとTrack IDの描画が済んだ画像を `submit(frame, source_time=...)` で受け、画像copy後に最大2枚の有界queueへ渡します。JPEG符号化とPublisher生成・送信・解放はworker内で行うため、Zenoh待ちや再試行待ちで呼び出し元を塞ぎません。queue満杯・入力不正・符号化失敗・送信失敗はdropとして数え、`frame_seq`は進みます。

再接続が必要な運用では `publisher_factory` を渡してください。既存のPublisherを直接注入する形式では、送信失敗後に同一Publisherを再利用し、自動再生成しません。factory形式ではPublisherをworker内で生成し、生成・送信失敗後に失敗フレームは再送せず破棄します。次の新規フレームで1秒、2秒、4秒、最大8秒の指数backoff後に再生成を試します。正常なZenoh `put` API呼出でbackoffを初期化します。`publisher_init_failures`、`encoding_failures`、`publish_failures`、`publisher_close_failures`、`dropped_frames`、`successful_send_calls`で動作を観測できます。`successful_send_calls`はAPI呼出成功数で、Consumerへの配達確認数ではありません。Zenoh Pub/SubにはConsumer不在を確認する応答がないため、未接続を自動検知しません。通信が戻るまで保持するdurable queueや全フレーム配送保証もありません。

現行IO_ENVのCapture画像はrawとして送信します。実カメラからの実ウィンドウ表示は未確認です。

`io_env.zenoh_publisher.ZenohFramePublisher` はZenoh 1.10.2のSessionとstream Publisherを再利用し、JPEG payloadとUTF-8 JSON attachmentを同一Sampleで送ります。attachmentには契約のstream identity、連番、domain付きsource_time、寸法と、`{"service":"io_env","action":"publish","at":"...Z"}` のpath要素を格納します。`at`は送信API呼び出し直前のUTC時刻、source_timeは入力元が提供する時刻です。未知の場合は `{"kind":"unknown"}` とし、capture時刻を捏造しません。pathの最大イベント数は32、compact JSONは5 KiBを上限とし、超過時は送信を拒否します。

接続先は `FramePublisherSettings` の `connect_endpoint` と `listen_endpoint` で指定できます。両方を空にするとZenoh peerのlisten endpointは自動設定に任されます。Publisherは `close()` または `with` で解放してください。IO_ENV依存には `eclipse-zenoh==1.10.2` を追加しています。

以下は合成JPEGのPublisher CLIでkey、attachment、複数送信元の連番を確認する開発手順です。通常のIO_ENV画像表示には上のCompose起動方法を使います。

Consumerを先に起動します。Publisher A/Bそれぞれのendpointへ接続し、計4 Sampleを待ち受けます。

```bash
docker compose -p issue19-zenoh build service-a io-env
docker network create issue19-peer-check
docker run --detach --name issue19-consumer --network issue19-peer-check \
  -v "$PWD/tests/io_env:/tests/io_env:ro" issue19-zenoh-service-a \
  python /tests/io_env/zenoh_frame_consumer.py \
  --endpoint tcp/issue19-publisher-a:7447 \
  --endpoint tcp/issue19-publisher-b:7448 \
  --count 4 --minimum-streams 2 \
  --key 'miohiki/io-env/annotated-frames/v1/**'
```

専用Docker networkのPublisher Aはsequence `0,2,2` を送り、欠番 `1` と重複 `2` を作ります。

```bash
docker run --detach --name issue19-publisher-a \
  --network issue19-peer-check --network-alias issue19-publisher-a \
  -e PYTHONPATH=/app \
  -v "$PWD/tests/io_env:/tests/io_env:ro" \
  issue19-zenoh-io-env \
  python /tests/io_env/zenoh_frame_publisher.py \
  --io-env-id io-a --listen-endpoint tcp/0.0.0.0:7447 \
  --frame-sequences 0,2,2 --startup-delay-seconds 10 --keep-open-seconds 30
```

Publisher Bは別 endpointでConsumerへ直接接続し、別の送信元として1 Sampleを送ります。

```bash
docker run --rm --name issue19-publisher-b \
  --network issue19-peer-check --network-alias issue19-publisher-b \
  -e PYTHONPATH=/app \
  -v "$PWD/tests/io_env:/tests/io_env:ro" \
  issue19-zenoh-io-env \
  python /tests/io_env/zenoh_frame_publisher.py \
  --io-env-id io-b --listen-endpoint tcp/0.0.0.0:7448 \
  --frame-sequences 0 --startup-delay-seconds 10 --keep-open-seconds 3
```

Consumerはstream別のframe sequence、重複sequence、missing rangeをJSON summaryで表示します。Publisherの再起動試験はこの手順に含みません。

Consumer未接続の状態でPublisher CLIを実行すると、各フレームのJPEG encode回数と平均/p95時間、Zenoh `put` 呼び出しの平均/p95/max時間、process CPU時間、peak RSSを出力します。`put` はdelivery acknowledgmentではなく、測定結果は合成640x480画像の送信側値です。実描画映像と受信配達時間の性能を示すものではありません。確認後、`docker rm -f issue19-consumer issue19-publisher-a issue19-publisher-b` と `docker network rm issue19-peer-check` で名前付きtest containerと専用networkを削除します。
このPublisher CLIは合成JPEGを送る開発確認用です。通常のCapture画像の送信は上のCompose起動方法を使います。

## Zenoh の動作確認

Docker Engine と Docker Compose が必要です。`data/HD/`、`data/FHD/`、`data/QHD/` の `frame_001.png`〜`frame_003.png` を用意し、リポジトリのルートから実行します。各イメージは画像のコピーを `/data` に持ち、データ転送には共有 Volume や IPC を使いません。入力画像を変更した場合は再ビルドしてください。

```bash
docker compose -p miohiki-ab-demo up --build -d service-a service-b
docker compose -p miohiki-ab-demo logs
docker compose -p miohiki-ab-demo exec -T service-a python -m common.zenoh_frames service-b HD
docker compose -p miohiki-ab-demo exec -T service-b python -m common.zenoh_frames service-a QHD
docker compose -p miohiki-ab-demo down
```

両サービスは Zenoh の peer / TCP で接続し、それぞれの Queryable がメモリに保持した画像を応答します。取得側は必要なタイミングで Query を発行します。`HD`、`FHD`、`QHD` を指定でき、各画像は既定で 2 秒ごとに 3 フレームを巡回します。結果の `id`、`generation`、`size`、`sha256` は応答データから検証されます。環境変数 `FRAME_INTERVAL` で更新周期を変更できます。応答なしはタイムアウトとして扱います。

各サービスは独立した `pyproject.toml` と `uv.lock` で Zenoh と pytest を管理し、uv でコンテナのシステム Python に同期します。Python 3.9 は互換性検証用です。旧 RDMA 調査の経緯は [調査結果](docs/research/rdma-poc-outcome.md) を参照してください。

### 単体テスト

既存コンテナ内で実行します。各コマンドはリポジトリのルートで実行してください。共通テストは各コンテナの一時ディレクトリにコピーします。IO_ENV 固有テストは上記の IO_ENV 用コマンドで実行します。

```bash
for service in service-a service-b; do
  test_dir=$(docker compose -p miohiki-ab-demo exec -T "$service" mktemp -d)
  docker compose -p miohiki-ab-demo cp tests/common/. "$service:$test_dir/"
  docker compose -p miohiki-ab-demo cp pytest.ini "$service:$test_dir/pytest.ini"
  docker compose -p miohiki-ab-demo exec -T -e PYTHONPATH=/app "$service" python -m pytest -c "$test_dir/pytest.ini" "$test_dir" --collect-only -q
  docker compose -p miohiki-ab-demo exec -T -e PYTHONPATH=/app "$service" python -m pytest -c "$test_dir/pytest.ini" "$test_dir" -v
done
```

テスト実装は [単体テスト方針](.codex/guidelines/unit-test-policy.md) を参照してください。

## 索引

- [ディレクトリ構成](#ディレクトリ構成)：主要なファイルと役割
- [Codex での進め方](#codex-での進め方)：要件整理、技術調査、設計、開発の依頼例
- [記録と成果物](#記録と成果物)：議論記録と承認済み文書の保存先
- [共通の作業ルール](AGENTS.md)：作業方針
- [成果物と作業記録の規約](.codex/guidelines/worklog-policy.md)：引継ぎ、並列作業と再開
- [コーディング・設計規約](.codex/guidelines/coding-standards.md)：設計・実装・テスト・レビューの共通規約
- [Git・ブランチ・PR のルール](.codex/guidelines/git-workflow.md)：ブランチ命名、コミット、レビュー、PR の運用
- [ブランチ作成の手順](.agents/skills/wf-branch/SKILL.md)：作業ブランチの準備と確認事項
- [RDMA Pull の検証方針](docs/rdma-pull-validation-policy.md)：サービス A・B 間の画像取得と検証段階
- [プロジェクト要件の概要](docs/requirements/mot-project-overview.md)：合意済み方針、提案、未決事項
- [MOT 要件定義書（現行状態）](docs/requirements/mot-requirements.md)：機能要件・非機能要件・受け入れ条件と未決事項
- [ガイドライン一覧](.codex/guidelines/README.md)：現行の Agent/Codex 運用規則
- [マルチエージェントの使い方](.codex/guidelines/multi-agent-workflow.md)：Skill、専門 Agent、検証済み範囲
- [複数タスクの一括Issue化](worklog/batches/README.md)：候補、承認、再開の記録形式

要件は `docs/requirements/`、現行運用規則は `.codex/guidelines/`、議論・作業経緯は `worklog/` を参照してください。

開発作業での Agent の役割と委譲方法は [開発段階の方針](.codex/guidelines/development-agent-policy.md) を参照してください。実装担当には実行環境で利用可能な汎用 `worker` を使います。

タスク定義・Issue 作成は、単一タスクなら `$create-task`、複数候補の洗い出し・一括承認・Issue化なら `$flow-task-batch` を利用します。Issue を起点とする開発全体は `$flow-development`、各工程は `$wf-plan`、`$wf-implement`、`$wf-test`、`$wf-verify`、`$wf-review` を利用できます。設計には既存の `$flow-design` を使います。Skill の発見は実行環境に依存し、追加後は新しい Codex セッションが必要な場合があります。

Issue、ブランチ、PR の手順は `$wf-issue`、`$wf-branch`、`$wf-pr` を利用し、Git 操作の詳細は [Git ワークフロー](.codex/guidelines/git-workflow.md) を参照してください。PR 作成前の独立レビューに加え、作成後に差分・本文・CI などを自己レビューします。PR の最終承認とマージは人間が行います。

Research Agent Skillsには文献の書誌情報を照合する `citation-verification` が含まれます。外部APIへ公開書誌メタデータを送るため、実行前にタスク単位の許可を確認してください。原稿・非公開情報は入力せず、`.bib` を書き換える `--annotate` は使いません。詳細はプラグイン同梱Skillの説明を参照してください。

このプロジェクト用のPlugin Marketplaceは `.agents/plugins/marketplace.json` で管理し、Superpowers v7.0.2、Research Agent Skills v1.2.0、Software-Engineering-Skills v1.0.0 の要件定義関連スキルを登録しています。`.codex/config.toml`でこのプロジェクト内のPluginを有効化しています。Software-Engineering-Skills は上流の MIT ライセンスで、必要な2スキルと参照資料のみを `plugins/software-engineering-skills/` に固定しています。初回はCodexアプリを再起動してMarketplaceを再読み込みしてください。自動反映されない場合はPlugins Directoryで「Miohiki Project Plugins」を開き、各Pluginをインストールしてください。この設定は信頼済みプロジェクトのCodexでの有効化を指定します。プラグインのキャッシュ自体はユーザー領域に保存され、ファイルアクセスをプロジェクト内に制限するサンドボックス設定ではありません。既存のAGENTS.mdと承認・Git・worklog規則が優先します。

新しい作業では `main` に切り替えて `git pull --ff-only` で最新化し、そこから作業ブランチを作ります。先に変更した場合は対象を確認して stash に退避し、ブランチ作成後に復元・確認します。既存の変更や stash は保全します。

## Codex での進め方

リポジトリのルートで Codex を起動し、次のように Skill 名と議題を入力します。例の議題や成果物は必要なものに置き換えてください。

```bash
cd /path/to/miohiki
codex
```

### 要件を整理する

`flow-requirements` は、既存情報の確認に `project-discovery`、要件定義書の構造化に `requirements-engineering` を使いながら、目的・利用者・対象範囲・機能・受け入れ条件を整理して専門 Agent にレビューを依頼します。未決定事項はユーザーと確認し、承認前の提案は合意済み要件と区別します。[要件定義書テンプレート](docs/requirements/requirements-specification-template.md) は複製して使い、作業中の草案は Issue のタスク作業記録へ、合意済み仕様はレビュー後に `docs/requirements/` へ保存します。

```text
$flow-requirements
IO_ENV について、映像取得・表示・保存の要件を整理してください。
カメラは1台以上、Linux コンテナで OpenCV を使います。
```

既存の Markdown ファイルを議題として渡すこともできます。現行の要件は [MOT 要件定義書](docs/requirements/mot-requirements.md)、背景を含む要件の検討事項は [プロジェクト要件の概要](docs/requirements/mot-project-overview.md) を参照してください。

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

`create-task` は依頼から4項目のタスクを整理し、承認後に Issue を作成します。`flow-development` は Issue を起点にタスク種別に応じて調査・設計・実装・検証・独立レビュー・PR を扱います。未決事項に直接依存する作業のみ保留し、承認済みの独立した範囲は進めます。

```text
$create-task IO_ENV の映像取得機能を開発するタスクを作成してください。
$flow-development #123
```

この例では作成済み Issue の承認済み範囲を実行します。未決事項に直接依存する部分は保留し、独立して実行できる作業を続けます。Issue 作成・push・PR 作成には対象リポジトリの権限と、その操作を含む承認が必要です。最終的な PR 承認とマージは人間が行います。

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

タスク固有の報告書はタスクの `report.md`、複数タスクにまたがる報告などは `worklog/reports/` に保存します。会話・議論のログや承認済み仕様とは区別し、事実と提案、実測と期待、未検証事項を明示します。

権限・認証などで操作が失敗した場合は、実施済みの内容とともに、状況に合った手動コマンド・確認方法・再開点を案内します。

## 記録と成果物

- `worklog/tasks/issue-{番号}-{要約}/`：Issue の写しと、必要に応じ調査・計画・レビュー・報告および簡潔な経緯。過去の `worklog/` は保持します。
- `worklog/reports/`：調査、技術判断、実験結果や進捗の報告書。`data/output/` は実験の生データ・生成物に使います。
- `.codex/guidelines/`：現在の Agent/Codex 運用規則。
- `docs/requirements/`：承認済み要件。承認済み設計・判断・実装計画は必要に応じて `docs/architecture/`、`docs/decisions/`、`docs/plans/` に記録します。

詳しい手順と、実際に検証済みの範囲は [マルチエージェントの検討環境](.codex/guidelines/multi-agent-workflow.md) を参照してください。
