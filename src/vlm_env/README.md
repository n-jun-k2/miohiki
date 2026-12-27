# VLM_ENVの画像推論CLI

画像1枚とプロンプトをQwen3-VLへ渡す簡易CLIです。応答、元画像の解像度、モデルロード時間、推論時間、CPU RAM、GPUメモリをJSONで表示します。`--model` にはQwen3-VL形式のモデルIDを指定できます。

## 実行

画像を `data/` に置き、WSL2 Ubuntuのリポジトリルートで実行します。Composeの設定ではNVIDIA GPUを使います。初回はHugging Faceからモデルを取得し、Dockerボリュームにキャッシュします。

```bash
docker compose build vlm-env
docker compose run --rm --no-deps vlm-env \
  --image /data/sample.jpg \
  --prompt '画像に写っているものと、それぞれの位置や外観を説明してください。' \
  --output-json /output/result.json
```

`--output-json` を指定すると標準出力に加え、上の例では `data/output/result.json` にも保存します。既定のモデルは [Qwen3-VL-2B-Instruct](https://huggingface.co/Qwen/Qwen3-VL-2B-Instruct) です。`--max-new-tokens` で最大生成トークン数を設定できます。

GPUメモリは生成中のPyTorchの割り当て量と予約量のピークです。CPU RAMは生成の前後に取得したプロセスのRSSです。初回のモデルロード時間には重みの取得時間も含まれます。解像度別に推論時間を比較する場合は、モデル、プロンプト、最大生成トークン数を揃えてください。

## 認識位置をBBOX画像に出力

座標をJSON配列で返すプロンプトと `--output-bbox-image` を指定します。各要素に `label` と、0〜1000に正規化した `bbox_2d`（左、上、右、下）の整数4個が必要です。

```bash
docker compose build vlm-env
docker compose run --rm --no-deps -T vlm-env \
  --image /data/GenericMOT_JPEG_Sequence/stock-3/img1/000001.jpg \
  --prompt 'Locate the most prominent wolf and the most prominent bison. Return only a JSON array with at most two objects, one per class. Each object must contain only label and bbox_2d. Use bbox_2d as four integers (left, top, right, bottom), normalized to 0-1000 over the full image. Omit any class that is not visible.' \
  --max-new-tokens 768 --quantization nf4 \
  --output-json /output/bbox-result.json \
  --output-bbox-image /output/bbox-result.png
```

PNGにはモデルが返した枠とラベルを描画します。途中で切れたJSONや不正な座標はエラーにし、`--output-json` を併用すれば元の応答を確認できます。空の配列では枠のないPNGを保存します。

## GenericMOTのフルHD画像での実測

Issue #77の初回確認として、`GenericMOT_JPEG_Sequence/stock-3/img1/000001.jpg`（1920×1080）を1回実行しました。画像のSHA-256は `d0eab4501d2e5cbd907105774d2e3bb04d6853d19f49965f5dafab2060ad5811` です。

NVIDIA GeForce RTX 5080、WSL2 Docker、PyTorch 2.7.1+cu128、Transformers 4.57.6で実行しました。モデルは `Qwen/Qwen3-VL-2B-Instruct` のリビジョン `89644892e4d85e24eaac8bacfd4f463576704203` です。配布のBF16重みを使用し、量子化は適用していません。

```bash
docker compose run --rm --no-deps -T vlm-env \
  --image /data/GenericMOT_JPEG_Sequence/stock-3/img1/000001.jpg \
  --prompt 'List the visible objects, their approximate positions, and distinguishing appearance. Answer in three short bullets.' \
  --max-new-tokens 128 --output-json /output/issue77-stock-3-000001.json
```

| 項目 | 実測値 |
| --- | ---: |
| モデルとプロセッサの初回ロード | 31.63 秒 |
| 応答生成 | 5.46 秒 |
| CPU RAM（生成前 RSS） | 1,125.77 MiB |
| CPU RAM（生成後 RSS） | 2,349.06 MiB |
| GPUメモリ（生成中の割り当てピーク） | 4,478.61 MiB |
| GPUメモリ（生成中の予約ピーク） | 4,708.00 MiB |

生成時間は画像前処理とテキストへのデコードを含みません。CPU RAMは2時点のサンプルです。GPUメモリはPyTorchの計測値で、今回の設定では割り当てピークが約4.37 GiBとなり、目標の2〜3 GiBを超えました。

モデルの応答は次のとおりです。

> - A group of wolves, with grey and brown fur, are scattered across a snowy landscape, some standing and others in motion.
> - A herd of bison, with dark brown and grey coats and large, shaggy horns, are gathered on the right side of the image.
> - The ground is covered in snow, with visible tracks and footprints, and the sunlight casts long shadows.

これはモデルの出力例です。種別や位置を正解データと照合する評価と、解像度を変えた比較は今後の検証項目です。

## 同じフルHD画像での4bit量子化比較

同じRTX 5080、画像、プロンプト、モデルのリビジョン、最大128生成トークンで、4bitとBF16を別々のプロセスで1回ずつ実行しました。両方とも同じキャッシュ済み重みを使いました。4bitは [bitsandbytes](https://huggingface.co/docs/transformers/v4.57.0/en/quantization/bitsandbytes) 0.49.2のNF4で、二重量子化を有効にし、計算にはBF16を使っています。

再現するには `docker compose build vlm-env` の後、上記コマンドに `--quantization nf4` を追加します。BF16では `--quantization none` を指定します。キャッシュ済みの環境で測る場合は `docker compose run` のオプションに `-e HF_HUB_OFFLINE=1` を追加します。

| 項目 | BF16（再測定） | 4bit NF4 |
| --- | ---: | ---: |
| キャッシュ済みモデルのロード | 1.25 秒 | 5.17 秒 |
| 応答生成 | 4.81 秒 | 5.40 秒 |
| 生成トークン数 | 91 | 53 |
| CPU RAM（生成前 RSS） | 1,076.58 MiB | 1,049.55 MiB |
| CPU RAM（生成後 RSS） | 2,288.30 MiB | 2,323.11 MiB |
| GPUメモリ（ロード時の割り当てピーク） | 4,057.96 MiB | 2,028.97 MiB |
| GPUメモリ（ロード時の予約ピーク） | 4,078.00 MiB | 2,130.00 MiB |
| GPUメモリ（生成時の割り当てピーク） | 4,478.61 MiB | 1,927.29 MiB |
| GPUメモリ（生成時の予約ピーク） | 4,708.00 MiB | 2,134.00 MiB |

4bitのPyTorch予約ピークはロード時・生成時ともに3 GB未満で、最大は約2.24 GB（2.08 GiB）でした。生成時の予約ピークはBF16から約55%減りました。CUDAコンテキストなどPyTorchの管理外の使用量は含まないため、3 GB搭載GPUで動作するかは実機での確認が必要です。

前回のBF16は生成に5.46秒、今回の4bitは5.40秒でした。同じキャッシュ条件で再測定したBF16（4.81秒）に対しては、4bitが約0.59秒長くかかりました。各条件1回で、出力のトークン数も異なります。

### 4bit NF4の応答

> - A group of wolves is scattered across the snowy landscape, moving in various directions.
> - A herd of bison is gathered on the right side of the image, facing toward the right.
> - The terrain is covered in snow with visible footprints and tracks.

### BF16再測定の応答

> - A group of wolves is scattered across a snowy landscape, with some walking and others standing, creating a pattern of movement.
> - The wolves are primarily light brown and gray in color, with some darker patches, and their shadows are cast long due to the sunlight.
> - A herd of bison is clustered on the right side of the image, with their dark brown and black fur, and they are standing close together, some with their heads lowered.

4bitも最初のBF16と同様にオオカミ、右側のバイソン、雪上の足跡に言及しました。4bitでは毛色や影の記述が省かれ、バイソンが右向きという記述が加わりました。BF16同士でも出力が異なるため、この差だけから量子化の影響や認識精度は判断できません。

## Florence-2-baseで画像読み込みからBBOXを得るまでの計測

[MicrosoftのFlorence-2-base](https://huggingface.co/microsoft/Florence-2-base)（0.23B、MIT）の[Transformersネイティブ変換版](https://huggingface.co/florence-community/Florence-2-base/tree/00921df66db728a9ceb750f5eca43e5c203a2051)を使います。タスク用プロンプトは物体検出の `<OD>`、量子化なしのFP16、サンプリングなし、ビーム1、最大生成512トークンです。固定したSafetensorsをネイティブ実装で読み込みます。

[PR #79のBBOX検証](https://github.com/n-jun-k2/miohiki/pull/79#issuecomment-8110225103)と同一のGMOT-40フレーム `stock-3/img1/000001.jpg`（1920×1080、SHA-256 `d0eab4501d2e5cbd907105774d2e3bb04d6853d19f49965f5dafab2060ad5811`）を使用しました。元のJPEGを入力し、プロセッサーが内部で768×768へ変換します。座標は `post_process_generation` に元画像の寸法を渡してピクセルに戻しました。今回の環境ではデコード時に座標タグへ入る区切り空白を取り除いてから、数値やラベルを変更せずネイティブ後処理へ渡します。

WSL2のリポジトリルートで、画像を `data/GenericMOT_JPEG_Sequence/stock-3/img1/000001.jpg` に置いて実行します。

```bash
docker compose build vlm-env
docker compose run --rm --no-deps -T --entrypoint python vlm-env \
  -m vlm_env.benchmark_florence \
  --image /data/GenericMOT_JPEG_Sequence/stock-3/img1/000001.jpg \
  --output-json /output/florence2-base-od.json \
  --output-bbox-image /output/florence2-base-od.png
```

初回は公式変換版の重みを取得します。キャッシュを用意して `docker compose run` に `-e HF_HUB_OFFLINE=1` を渡せば、重みのダウンロードをロード計測から外せます。JSONには生の応答、検証した座標、初回およびウォーム試行ごとの時間・GPUメモリを保存します。PNGはウォーム測定の1回目の予測枠を描きます。空の予測、不正座標、上限で途切れた生成は成功に数えません。

### RTX 5080での実測

WSL2 Docker、PyTorch 2.7.1+cu128、Transformers 4.57.6。モデルとプロセッサーをロードした後、JPEGを開く直前から、デコード、RGB変換、画像前処理、GPU転送、生成、座標後処理を経て、CPU上で有効な座標を確認するまでを計測しました。GPUは開始前と終了時に同期しました。PNGの描画やJSON・PNG保存は計測外です。

| フェーズ | 処理時間 | GPU割り当て / 予約ピーク |
| --- | ---: | ---: |
| キャッシュ済みモデルとプロセッサーのロード | 0.608秒 | 452.08 / 472 MiB |
| ロード直後の最初のフレーム | 1.871秒 | 627.48 / 660 MiB |
| 初回後に3回ウォームアップし、同じフレームを20回計測 | 中央値 0.551秒、p95 0.775秒、最大 0.789秒 | 627.48 / 678 MiB |

ウォーム測定では20回すべてで1秒未満でした。ロード直後の初回は1秒を超えています。同じファイルを繰り返し読み込んでおり、OSのファイルキャッシュは無効化していません。p95はnearest-rank法で、GPUは各フェーズでPyTorchの統計をリセットして取得した常駐重みを含むピークです。予約ピーク678 MiBは約0.71 GBで、GPU全体の値や少容量カードでの動作実証ではありません。CPUプロセスのRSSはロード後817.88 MiB、全推論後2,024.34 MiBで、いずれもその時点の値です。

全試行で21件の `animal` ラベル付き予測枠を返しました。種名は区別しておらず、個体の枠のほか、複数頭を覆う広い枠や重なりがありました。予測座標は正解ラベルと照合していません。PR #79のQwen3-VL-2Bは種名を指定したBBOX生成のみを測ったため、画像読み込みから座標取得までの直接比較には使えません。
