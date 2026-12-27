# miohiki

複数のDetection結果やSOTを元に、なるべく依存を減らしたMOT開発。

今後の開発は [IO_ENV と Track_ENV を Zenoh で接続する構成](docs/architecture/io-track-zenoh-validation.md)を主軸とし、固定BBOXによる初期検証から進めます。通信契約やデータ保持方式などの詳細は未決定です。

## ディレクトリ構成

主要なファイルとディレクトリは次のとおりです。

```text
.
├── compose.yaml                  # IO_ENV の Compose 設定
├── compose.usb-camera.yaml       # USB カメラ用の追加設定
├── docker/
│   └── io-env/Dockerfile         # IO_ENV のイメージ
├── src/
│   ├── io_env/                   # IO_ENV のコードと uv 依存定義
│   └── common/                   # サービス間で共通利用するコード
├── tests/                        # 単体テスト（io_env/ は IO_ENV 用）
├── data/                         # 各自が用意する動画などのデータ
├── docs/                         # 要件・設計・調査の正本
├── .agents/plugins/              # Plugin Marketplace の設定
├── .codex/                       # Codex の設定・Agent 定義・ガイドライン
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

## VLM_ENV の画像推論

画像1枚とプロンプトでVLMの応答と実行時の計測値を確認できます。[VLM_ENVの実行手順](src/vlm_env/README.md)

## IO_ENV の起動とテスト

Docker Engine、Docker Compose、およびホスト側で接続可能なX Serverが必要です。動画入力では動画ファイルも必要です。動画を `data/` 以下に置き、IO_ENVから見えるパスを `VIDEO_PATH` に指定します。既定値は `/data/video.mp4` です。Composeはリポジトリの `data/` を `/data` に読み書き可能でマウントします。

WSL2ではWSLgが提供するX11を使います。ComposeはWSLの `/tmp/.X11-unix` をコンテナにマウントし、`DISPLAY` の既定値を `:0` にします。WSLgが有効な通常のUbuntuではWindows側へX Serverを追加インストールする必要はありません。別のX Serverを使う場合は、コンテナから到達できる表示先を `DISPLAY` に設定してください。

動画を再生するにはリポジトリのルートで実行します。動画のFPSに合わせてフレームを表示し、動画末尾で正常終了します。ウィンドウで `q` を押すと再生を終了します。動画を開けない場合はエラーを出して終了コード1、`VIDEO_PATH` が空の場合は終了コード2で終了します。

動画の再生速度は `VIDEO_PLAYBACK_FPS` に正の有限 FPS を指定して変更できます。未指定時は動画の FPS を使用します。例えば、確認用に 10 FPS で再生する場合は次のように指定します。カメラ入力には適用しません。処理が追いつかない場合は指定 FPS より遅くなります。

```bash
VIDEO_PLAYBACK_FPS=10 VIDEO_PATH=/data/video.mp4 docker compose run --rm io-env
```

初期BBOXは、最初に取得したフレームの中央に幅・高さ各25%で置き、動画の間は同じピクセル座標で固定します。必要なら `BBOX_X`、`BBOX_Y`、`BBOX_WIDTH`、`BBOX_HEIGHT` をすべて整数ピクセルで指定できます。4項目を一部だけ指定した場合や、フレーム外にはみ出す場合は設定エラーになります。

```bash
BBOX_X=320 BBOX_Y=180 BBOX_WIDTH=320 BBOX_HEIGHT=180 VIDEO_PATH=/data/videos/sample.mp4 docker compose run --rm io-env
```

IO_ENVと確認用viewerはZenohの同じSHM設定と共有IPC namespaceで起動します。アプリケーションはSHMとネットワーク転送で通信処理を切り替えません。SHM転送の実利用を含むTrack_ENVとの結合確認は別途行います。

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

動画・カメラの表示中にウィンドウで `q` を押すとCaptureとウィンドウを解放して終了します。IO_ENVはPython 3.12とuvを使用し、`src/io_env/pyproject.toml` と `uv.lock` の依存をコンテナのシステムPythonに同期します。BBOXの座標計算と検証にはNumPyを使用します。pytestの日本語ケース名はルートの `pytest.ini` で表示を設定しています。

映像入力の開始・解放とフレームの反復は共通モジュール `common.cv_helper` にまとめています。`open_video_capture` で Capture を開き、`read_frames` でフレームを順次取得します。

ログのレベルと出力形式は `src/common/logging.ini` で共通管理します。各コンテナのエントリーポイントで `common.logging_config.configure_logging()` を呼び出して設定を読み込みます。既定では INFO 以上を標準エラー出力に出します。

### IO_ENV画像を別コンテナで表示する

`io-env` はCapture画像をZenohで配信し、デバッグ用サービス `io-env-viewer` が別コンテナで受信・表示します。viewerは画像配信の目視確認用であり、追跡処理には使用しません。BBOX/Track IDの描画処理は現行IO_ENVにないため、metadataは `overlay_profile: raw` です。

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

`common.zenoh_publisher.ZenohFramePublisher` はZenoh 1.10.2のSessionとstream Publisherを再利用し、JPEG payloadとUTF-8 JSON attachmentを同一Sampleで送ります。attachmentには契約のstream identity、連番、domain付きsource_time、寸法、指定BBOXと、`{"service":"io_env","action":"publish","at":"...Z"}` のpath要素を格納します。`at`は送信API呼び出し直前のUTC時刻、source_timeは入力元が提供する時刻です。未知の場合は `{"kind":"unknown"}` とし、capture時刻を捏造しません。pathの最大イベント数は32、compact JSONは5 KiBを上限とし、超過時は送信を拒否します。
Zenoh の接続設定、画像 Sample の形式と検証、追跡結果の SHM 配信は `src/common/` に置き、IO_ENV と LightFC の両イメージから利用します。BBOX の入力・初期位置の生成・フレーム境界検証も `src/common/bbox.py` に集約しています。

接続先は `FramePublisherSettings` の `connect_endpoint` と `listen_endpoint` で指定できます。両方を空にするとZenoh peerのlisten endpointは自動設定に任されます。Publisherは `close()` または `with` で解放してください。IO_ENV依存には `eclipse-zenoh==1.10.2` を追加しています。

以下は合成JPEGのPublisher CLIでkey、attachment、複数送信元の連番を確認する開発手順です。通常のIO_ENV画像表示には上のCompose起動方法を使います。

Consumerを先に起動します。Publisher A/Bそれぞれのendpointへ接続し、計4 Sampleを待ち受けます。

```bash
docker compose -p issue19-zenoh build io-env
docker network create issue19-peer-check
docker run --detach --name issue19-consumer --network issue19-peer-check \
  -v "$PWD/tests/io_env:/tests/io_env:ro" issue19-zenoh-io-env \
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

## 索引

- [ディレクトリ構成](#ディレクトリ構成)：主要なファイルと役割
- [Codex での進め方](#codex-での進め方)：要件整理、技術調査、設計、開発の依頼例
- [記録と成果物](#記録と成果物)：議論記録と承認済み文書の保存先
- [共通の作業ルール](AGENTS.md)：作業方針
- [IO_ENV と Track_ENV の Zenoh 構成](docs/architecture/io-track-zenoh-validation.md)：今後の開発方針と初期検証
- [引継ぎと成果物の扱い](.codex/guidelines/worklog-policy.md)：報告と引継ぎ
- [コーディング・設計規約](.codex/guidelines/coding-standards.md)：設計・実装・テスト・レビューの共通規約
- [Git・ブランチ・PR のルール](.codex/guidelines/git-workflow.md)：ブランチ命名、コミット、レビュー、PR の運用
- [ガイドライン一覧](.codex/guidelines/README.md)：現行の Agent/Codex 運用規則
- [マルチエージェントの使い方](.codex/guidelines/multi-agent-workflow.md)：専門 Agent と成果物の扱い

開発方針は Zenoh 構成文書、現行運用規則は `.codex/guidelines/` を参照してください。

開発作業での Agent の役割と委譲方法は [開発段階の方針](.codex/guidelines/development-agent-policy.md) を参照してください。実装担当には実行環境で利用可能な汎用 `worker` を使います。

タスクは Goal、Context Pointers、Constraints、Done When の4項目で定義し、Issue を起点に進めます。Git・GitHub 操作は [Git ワークフロー](.codex/guidelines/git-workflow.md) を参照してください。PR の最終承認とマージは人間が行います。

Research Agent Skillsには文献の書誌情報を照合する `citation-verification` が含まれます。外部APIへ公開書誌メタデータを送るため、実行前にタスク単位の許可を確認してください。原稿・非公開情報は入力せず、`.bib` を書き換える `--annotate` は使いません。詳細はプラグイン同梱Skillの説明を参照してください。

このプロジェクト用のPlugin Marketplaceは `.agents/plugins/marketplace.json` で管理し、Superpowers v7.0.2、Research Agent Skills v1.2.0、Software-Engineering-Skills v1.0.0 を上流から登録しています。`.codex/config.toml`でこのプロジェクト内のPluginを有効化しています。Software-Engineering-Skills は上流の MIT ライセンスで、スキルは上流版を使用します。Codexアプリを再起動してMarketplaceを再読み込みしてください。自動反映されない場合はPlugins Directoryで「Miohiki Project Plugins」を開き、各Pluginをインストールしてください。この設定は信頼済みプロジェクトのCodexでの有効化を指定します。プラグインのキャッシュ自体はユーザー領域に保存され、ファイルアクセスをプロジェクト内に制限するサンドボックス設定ではありません。スキルは原則としてサードパーティ製プラグインを利用します。既存のAGENTS.mdと承認・Git・テスト・Docker規則が優先します。

新しい作業では `main` に切り替えて `git pull --ff-only` で最新化し、そこから作業ブランチを作ります。先に変更した場合は対象を確認して stash に退避し、ブランチ作成後に復元・確認します。既存の変更や stash は保全します。

## Codex での進め方

リポジトリのルートで Codex を起動し、要件整理、調査、設計、実装や検証を自然文で依頼します。必要に応じて、導入済みプラグインから目的に合うスキルを選びます。利用可能なスキルは実行環境に依存し、プラグイン追加後は新しいセッションが必要な場合があります。

自然文で依頼すると、目的に合うスキルを選んで利用できます。特定のスキルを指定したい場合は、次のようにプラグイン名とスキル名を伝えます。

### Superpowers：開発の進め方

原因調査、計画、検証などに利用できます。

```text
superpowers:systematic-debugging を使って、映像取得が途中で止まる原因を調べてください。
superpowers:writing-plans を使って、承認済み設計から実装と検証の計画を作ってください。
superpowers:verification-before-completion を使って、変更の完了条件と検証結果を確認してください。
```

### Software Engineering Skills：現状把握と要件整理

```text
software-engineering-skills:project-discovery を使って、このリポジトリの映像取得機能の現状と未決事項を整理してください。
software-engineering-skills:requirements-engineering を使って、複数カメラ対応の機能要件と受け入れ条件を整理してください。
```


### Research Agent Skills：調査と実験

```text
research-agent-skills:literature-review を使って、Detection と SOT を組み合わせた MOT の先行研究を調査してください。
research-agent-skills:experimental-design を使って、追跡精度と処理遅延を比較する実験を計画してください。
```

スキルを利用する前に、必要なライセンス、依存関係、ネットワークアクセス、ファイル変更を確認します。プラグイン導入はそれらの操作を包括的に承認するものではありません。権限・認証などで操作が失敗した場合は、実施済みの内容とともに、状況に合った手動コマンド・確認方法・再開点を案内します。

## 記録と成果物

報告は原則として会話内で行い、ユーザーが保存先を指定した場合に保存します。`docs/` は承認済み要件・設計・判断、`data/output/` は実験の生データ・生成物に使います。現在の Agent/Codex 運用規則は `.codex/guidelines/` を参照してください。

リポジトリに残す作業ログの保存先と分類ごとのルールは [作業ログ索引](worklog/README.md) から参照できます。

```text
worklog/
├── README.md   # 作業ログ索引
├── general/    # 日時ごとの相談・作業メモ
├── issues/     # Issue 番号ごとの作業と引き継ぎ
└── reports/    # 日時ごとの論文・技術調査
```

## Docker 開発ツール

WSL 上で Docker Engine を使い、Git と GitHub CLI を含むイメージをビルドします。ベースイメージと両ツールのバージョンは `docker/dev-tools/Dockerfile` で固定しています。

```bash
docker build -t miohiki-dev-tools:1 docker/dev-tools
./docker/dev-tools/run.sh git --version
./docker/dev-tools/run.sh gh --version
./docker/dev-tools/run.sh git status
./docker/dev-tools/run.sh gh repo view
```

`run.sh` は指定したコマンドを非対話で実行し、引数がない場合は使い方を表示します。既定ではこのリポジトリを `/workspace` に、ホストの `${GH_CONFIG_DIR:-$HOME/.config/gh}` を `/github-auth` に読み取り専用でマウントします。GitHub CLI の認証情報はイメージに含めません。実行前に使用アカウントを確認してください。別の場所を指定する例は次のとおりです。

GitHub の HTTPS リモートに対する Git 操作は、コンテナ内で GitHub CLI の credential helper を使って認証します。

認証は設定ディレクトリ内に保存された資格情報で確認しています。ホストの OS キーリングに保存した資格情報は、そのディレクトリだけのマウントでは利用できません。また、Alpine のパッケージ配布状況や間接依存は更新されるため、将来の再ビルドや完全に同一の成果物は保証されません。

```bash
./docker/dev-tools/run.sh --repo /path/to/repository --gh-config /path/to/gh-config -- git status
```

## LightFC の GPU 実行環境

Issue #64 の準備として、公式 [LightFC](https://github.com/LiYunfengLYF/LightFC) をイメージのビルド中に固定コミット `97dc3405ec8e8c5ad3d3ad95cae7f12e4f17b5b0` で取得します。公式リポジトリは MIT ライセンスです。CUDA 12.8 対応の PyTorch 2.7.1 イメージ（公式推奨の PyTorch 1.13 とは異なり、公式の学習済み重みによる検証は未実施）を使用します。NVIDIA GPU、対応ドライバー、Docker Engine の NVIDIA GPU 対応が必要です。

```bash
docker compose build lightfc
docker compose run --rm lightfc python -c 'import torch; print(torch.__version__, torch.version.cuda, torch.cuda.is_available())'
docker compose up -d lightfc
```

現在のサービスは環境準備用で、起動後は待機します。自動起動する追跡処理と Zenoh 通信は含まれません。ビルド時に `docker/lightfc/download_checkpoints.sh` で LightFC と LightFC-vit の学習済み重みを取得して `/opt/LightFC/checkpoints` に展開します。ビルドにはネットワーク接続が必要です。[公式リポジトリ](https://github.com/LiYunfengLYF/LightFC)で利用条件を確認してください。

追跡サンプルでは `data/` に動画を配置し、動画と展開された公式 LightFC-vit の重みのコンテナ内パス、先頭フレームの初期 BBOX（x、y、幅、高さ、ピクセル）、出力動画を指定します。JSON Lines 形式でフレーム番号と BBOX を標準出力へ出し、BBOX を描画した MP4 を保存します。`/output` は `data/output/` に対応します。既存の出力ファイルは上書きしません。

```bash
docker compose run --rm lightfc python /app/track_env/lightfc/sample.py \
  --video /data/video.mp4 --checkpoint /opt/LightFC/checkpoints/output/checkpoints/train/lightfc/baseline_v1_release_backbone_tinyvit/lightfc_ep0400.pth.tar --bbox 100 100 80 80 --output /output/tracked.mp4
```

上流にある PyTorch 旧内部 API の参照は、イメージ内で Python の文字列型に置き換えています。Python パッケージは `src/track_env/lightfc/pyproject.toml` と `uv.lock` を使って `uv` でベースイメージの Python に導入し、新しい仮想環境は作成しません。

IO_ENV が専用の Zenoh キーに配信する初期 BBOX で LightFC を初期化し、フレームを追跡するには、IO_ENV の表示環境と動画を用意してから次を実行します。IO_ENV の初期 BBOX は前述の `BBOX_X` 等で指定できます。

```bash
VIDEO_PATH=/data/video.mp4 docker compose up -d io-env
docker compose run --rm --no-deps lightfc python -u -m track_env.lightfc --count 3
```

初期 BBOX は `{INITIAL_BBOX_KEY}/{io_env_id}/{camera_id}/{publisher_session_id}` に整数の `[x, y, 幅, 高さ]` として繰り返し配信します。Compose では両サービスに同じ `INITIAL_BBOX_KEY` を設定し、既定の接頭辞は `miohiki/io-env/initial-bbox/v1` です。Track_ENV は接頭辞に `/**` を付けて購読し、`--bbox-key` で購読キー式を直接指定することもできます。接頭辞が空の場合、IO_ENV は BBOX を配信せず、Track_ENV は初期化を待機します。空の BBOX を受信した場合も初期化せず待機します。対応する配信元の BBOX が届いた後のフレームで初期化します。Track_ENV は最新フレームを最大 1 件保持し、処理中の中間フレームを破棄します。IO_ENV は従来どおりフレームを配信します。

画像フレームの接頭辞は両サービス共通の `FRAME_KEY` で指定します。既定値は `miohiki/io-env/annotated-frames/v1` で、IO_ENV はこの後ろに配信元識別子を付け、Track_ENV は接頭辞配下を購読します。別々に起動する場合も両サービスで同じ値を指定してください。

推定 BBOX を JSON Lines 形式で標準出力へ表示します。各行の `key` と `frame_seq` は元フレーム、`event` は `initialized` または `tracked` を示します。`--count` を省略すると Ctrl+C まで待ち受けます。`--checkpoint` で重み、`ZENOH_CONNECT` または `--endpoint` で接続先、`--key` で対象ストリームを変更できます。最初に初期化したストリーム以外と、重複または古いフレームは破棄します。購読前のフレームは受信できず、動画途中から初期化される場合があります。購読中の欠落や遅延、通信断、配信元の再起動時の扱いは未確定です。

Track_ENV は最新の追跡結果を Zenoh SHM バッファに保持し、IO_ENV は自分の Zenoh セッションから別スレッドで現在値を問い合わせます。IO_ENV は取得した結果を最新フレームに描画し、問い合わせに結果がない場合や取得に失敗した場合は保持済みの描画結果を空にします。BBOX が空になった場合、Track_ENV は出力を空にし、初期化を待機します。削除通知は使いません。問い合わせは約 100 ms 間隔で行い、最大 300 ms でタイムアウトするため、出力が空になってから表示に反映されるまで遅延があります。画像と結果のフレーム番号の同期や結果待ちは行わず、異なる時点の BBOX が描画されることがあります。

追跡結果は Zenoh SHM バッファに JSON を格納し、`miohiki/track-env/results/v1/lightfc/{io_env_id}/{camera_id}/{publisher_session_id}` に配信・問い合わせ応答します。`key` は元画像のキー、`frame_seq` はそのフレーム番号、`bbox` は `[x, y, 幅, 高さ]`、`event` は初期化または追跡を表します。結果は Track_ENV のプロセス内で最新 1 件のみ保持され、永続保存されません。SHM が不足した場合は配信エラーで終了します。

同一ホストの直接接続した別コンテナで、受信した追跡結果の `sample.payload.as_shm()` が `None` でないことを確認しました。別ホストへの転送は未検証です。IO_ENV 自身の購読・描画は同一ホストで実動画を用いて確認しました。Zenoh peer を第三者が中継する構成では検証用購読者に結果が届かず、経路は未確定です。LightFC に直接接続する検証では `LIGHTFC_ZENOH_LISTEN=tcp/0.0.0.0:7448` を設定し、接続元から `tcp/lightfc:7448` を使います。
