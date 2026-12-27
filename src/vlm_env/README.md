# VLM_ENVの画像推論CLI

画像1枚とプロンプトをQwen3-VLまたはQwen3.5へ渡す簡易CLIです。応答、元画像の解像度、モデルロード時間、推論時間、CPU RAM、GPUメモリをJSONで表示します。Qwen3.5では短い画像認識タスク向けに思考をオフにしています。

## 実行

画像を `data/` に置き、WSL2 Ubuntuのリポジトリルートで実行します。Composeの設定ではNVIDIA GPUを使います。初回はHugging Faceからモデルを取得し、Dockerボリュームにキャッシュします。

```bash
docker compose build vlm-env
docker compose run --rm --no-deps vlm-env \
  --image /data/sample.jpg \
  --prompt '画像に写っているものと、それぞれの位置や外観を説明してください。' \
  --output-json /output/result.json
```

`--output-json` を指定すると標準出力に加え、上の例では `data/output/result.json` にも保存します。既定のモデルは [Qwen3-VL-2B-Instruct](https://huggingface.co/Qwen/Qwen3-VL-2B-Instruct) です。`--model` でモデル、`--revision` で重みとプロセッサの版、`--max-new-tokens` で最大生成トークン数を指定できます。`--greedy` でサンプリングを無効にします。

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

## Qwen3.5-0.8Bの追加検証

[PR #79のBBOX検証](https://github.com/n-jun-k2/miohiki/pull/79#issuecomment-8110225103) と同じGMOT-40フルHD画像を使いました。画像のSHA-256は上記の実測と一致します。Qwen3.5-0.8Bの配布重みはApache-2.0です。この検証では重みを量子化せず、BF16で実行しました。[公式モデルカード](https://huggingface.co/Qwen/Qwen3.5-0.8B)・[重みのライセンス](https://huggingface.co/Qwen/Qwen3.5-0.8B/blob/2fc06364715b967f1860aea9cf38778875588b17/LICENSE)

RTX 5080、WSL2 Docker、PyTorch 2.7.1+cu128、Transformers 5.4.0を使用しました。以下の比較では旧モデルもこの環境で再実行し、両モデルともキャッシュ済み重み、サンプリングなし、各条件1回としました。Qwen3.5は思考をオフにし、PyTorch実装で実行しました。画像パッチグリッドは両モデルとも `[1, 68, 120]` で、パッチ寸法16からリサイズ後は1920×1088、空間結合後は2,040画像トークンです。

### 再現手順

```bash
docker compose build vlm-env
image=/data/GenericMOT_JPEG_Sequence/stock-3/img1/000001.jpg
model=Qwen/Qwen3.5-0.8B
revision=2fc06364715b967f1860aea9cf38778875588b17
prompt='List the visible objects, their approximate positions, and distinguishing appearance. Answer in three short bullets.'
docker compose run --rm --no-deps -T vlm-env \
  --image "$image" --model "$model" --revision "$revision" \
  --greedy --prompt "$prompt" --max-new-tokens 128 \
  --output-json /output/description.json
```

キャッシュ済みで実行するには `docker compose run` に `-e HF_HUB_OFFLINE=1` を加えます。旧モデルは `Qwen/Qwen3-VL-2B-Instruct`、リビジョン `89644892e4d85e24eaac8bacfd4f463576704203` に置き換えます。

BBOXの比較には次の共通プロンプトを使い、最大生成トークンを768に変更し、`--output-bbox-image /output/bbox.png` を加えました。JSONとPNGの保存先は実行ごとに変えています。

```text
Locate the most prominent wolf and the most prominent bison. Return only a JSON array with at most two objects, one per class. Each object must contain only label and bbox_2d. Use bbox_2d as four integers (left, top, right, bottom), normalized to 0-1000 over the full image. Omit any class that is not visible.
```

### 画像1枚の実測と応答

| モデルとプロンプト | ロード / 生成（秒） | 生成トークン | ロードGPU（割当 / 予約ピーク、MiB） | 生成GPU（割当 / 予約ピーク、MiB） | CPU RSS（生成前 / 後、MiB） |
| --- | ---: | ---: | ---: | ---: | ---: |
| Qwen3.5-0.8B BF16・自由記述 | 1.92 / 5.72 | 77 | 1,627 / 1,642 | 1,946 / 2,026 | 1,050 / 2,135 |
| Qwen3-VL-2B BF16・自由記述 | 5.31 / 5.35 | 93 | 4,058 / 4,078 | 4,503 / 4,704 | 1,021 / 2,072 |
| Qwen3.5-0.8B BF16・共通BBOX | 1.49 / 40.82 | 768（上限） | 1,627 / 1,642 | 1,953 / 2,026 | 1,054 / 2,124 |
| Qwen3-VL-2B BF16・共通BBOX | 1.38 / 6.21 | 95 | 4,058 / 4,078 | 4,512 / 4,704 | 1,011 / 2,118 |
| Qwen3-VL-2B NF4・共通BBOX | 3.49 / 6.16 | 77 | 1,528 / 1,566 | 1,961 / 2,168 | 1,177 / 2,147 |

新モデルは自由記述で右上のオオカミと右側のバイソンの群れを挙げました。旧モデルの今回の自由記述はオオカミの群れ、位置、毛並みの説明でした。新モデルの生成時予約ピークは2,026 MiB（約2.12 GB）で、旧モデルのBF16より約57%少なくなりました。CUDAコンテキストなどPyTorch管理外は計測していません。3 GBのGPUで実行できるかは未確認です。また、ロード時はモデルのキャッシュが存在していましたが、OS側のファイルキャッシュ状態は揃えていません。

共通BBOXプロンプトでは、新モデルは同じラベルの枠を繰り返して768トークンで途切れ、完結したJSONが得られませんでした。旧モデルのBF16はオオカミ `[683,159,730,220]` とバイソン `[830,538,922,655]` を返しました。今回の旧モデルNF4は一つのJSONオブジェクト内で異なる `label` と `bbox_2d` を重複して返したため、不正な応答として画像出力の対象から外しています。以前のPRで確認したNF4と今回はランタイムと生成設定が異なります。

### Qwen3.5の単一対象での追加試行

同じ画像を使い、最大生成トークン数を128にして下記プロンプトを個別に実行しました。比較表の共通BBOXとは別条件です。

```text
Locate one wolf in the image. Return one JSON array containing one object with keys bbox_2d and label. Use [left, top, right, bottom] on a 0-1000 scale.
Find the single bison in the foreground closest to the bottom-right corner. Return a JSON array with one object, with bbox_2d [left, top, right, bottom] normalized to 0-1000, and label bison. End the array after this one object.
```

| 対象 | Qwen3.5が出力した座標 | 生成時間 / トークン | 生成時GPU予約ピーク |
| --- | --- | ---: | ---: |
| オオカミ1頭 | `[681,167,724,222]` | 4.53秒 / 45 | 2,026 MiB |
| 右下の手前のバイソン1頭 | `[831,532,926,671]` | 4.04秒 / 46 | 2,026 MiB |

単にバイソン1頭と指定した追加試行も、128トークンで途切れて描画できませんでした。掲載する予測画像は完結した上記2応答を座標の補正なしで重ねたものです。正解座標との照合、複数画像での再現性、小さい対象や遮蔽の網羅評価は行っていません。
