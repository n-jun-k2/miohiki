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

## Florence-2-baseのGMOT-40カテゴリ別評価

上の単一フレーム計測と同じ常駐モデル、FP16、`<OD>`で、GMOT-40の10カテゴリ・全40系列を評価します。系列ごとに0始まりのJPEG連番の `floor((フレーム数 - 1) × q / 4)`（`q = 1, 2, 3`）を使用し、各カテゴリ12枚、計120枚を選びます。ウォームアップには単一フレーム計測の `stock-3/img1/000001.jpg` を3回使います。

1. **位置の再現率**は公式の対象枠のうち、予測とIoU 0.5以上で1対1対応できた割合です。ラベル名を使わず、対応の件数を最大化します。同一GT候補内はIoU降順・同値は予測の添字順で探索します。公式GTは追跡対象だけを付けているため、余った予測枠から精度やmAPは算出しません。
2. **カテゴリ名の整合**は位置が対応した枠を母数にします。初回の出力を読む前に決めたスクリプト内の同義語リストで照合し、`animal` や `vehicle` のような上位語を別に数えます。種や車種の正解ラベルは公式の追跡GTに含まれないため、個体単位での詳細な名前の正解率は算出できません。対象が系列によって変わる `stock` はカテゴリ名の整合率も対象外とし、返却名の実数を掲載します。GTの対象範囲は[GMOT-40論文](https://openaccess.thecvf.com/content/CVPR2021/papers/Bai_GMOT-40_A_Benchmark_for_Generic_Multiple_Object_Tracking_CVPR_2021_paper.pdf)のFigure 2で確認できます。
3. **時間**は上の単一フレーム計測と同じ範囲で、JPEGを開く直前から有効なCPU上のBBOX取得までです。無効な結果のGTは位置の集計に残し、有効結果の時間統計から外します。PNGの描画、GTとの対応、結果保存は時間計測外です。OSのファイルキャッシュは制御していません。

[GMOT-40公式ダウンロードページ](https://spritea.github.io/GMOT40/download.html)の画像を `data/GenericMOT_JPEG_Sequence/` に置いたうえで、WSL2のリポジトリルートから実行します。公式の[追跡アノテーションZIP](https://github.com/Spritea/GMOT40/releases/download/v0.1/track_label.zip)はスクリプトがSHA-256 `aecbca612d696ecd6a536aa381ac45de2d6a57430520fd8418ec15376c0e6515` を検証します。公式GTの `frame_id` はJPEGと同じ0始まりです。

```bash
mkdir -p data/output
curl -fL https://github.com/Spritea/GMOT40/releases/download/v0.1/track_label.zip \
  -o data/output/gmot40-track_label.zip
docker compose build vlm-env
docker compose run --rm --no-deps -T --entrypoint python vlm-env \
  -m vlm_env.benchmark_florence_gmot \
  --images /data/GenericMOT_JPEG_Sequence \
  --track-label-zip /output/gmot40-track_label.zip \
  --output /output/florence2-gmot40
```

`summary.json` は各カテゴリの集計を、`frames.json` は各フレームの生応答、予測座標、GT、対応、計測値と無効理由を保存します。代表画像はカテゴリごとの系列 `-0` の50%地点を2枚のPNGにまとめます。緑がGT、水色がモデルの予測枠とラベルです。GMOT-40（Bai et al., CVPR 2021、[CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/)）の画像を縮小し、GT・予測枠とラベルを追加しています。

### カテゴリ別の実測結果（RTX 5080）

120枚中114枚は1920×1080、3枚は1920×1012、3枚は1280×720でした。内部入力はすべて768×768です。公式GTは記録された座標で比較しました。各カテゴリ12枚すべてで有効なBBOXが返り、時間統計から除外した試行は0枚でした。p95はnearest-rankで、各カテゴリは12試行の最大値に相当します。

| GMOT-40カテゴリ | 位置対応 / GT（再現率） | 事前の同義語表と整合 / 対応 | 対応した予測名（件数） | p50 / p95（秒） | 1秒未満 |
| --- | ---: | ---: | --- | ---: | ---: |
| airplane | 202/238（84.9%） | 101/202 | helicopter 101、airplane 101 | 0.569 / 0.851 | 12/12 |
| ball | 15/423（3.5%） | 0/15 | coconut 15 | 0.264 / 0.976 | 12/12 |
| balloon | 408/495（82.4%） | 377/408 | balloon 377、lantern 31 | 1.097 / 1.478 | 5/12 |
| bird | 224/444（50.5%） | 174/224 | bird 154、penguin 50、duck 20 | 0.638 / 1.274 | 11/12 |
| boat | 231/321（72.0%） | 215/231 | boat 215、kite 16 | 0.559 / 1.066 | 11/12 |
| car | 187/356（52.5%） | 105/187 | car 105、land vehicle 82 | 0.453 / 1.052 | 11/12 |
| fish | 333/531（62.7%） | 333/333 | fish 333 | 0.946 / 1.630 | 6/12 |
| insect | 141/336（42.0%） | 130/141 | bee 74、insect 47、animal 11、ant 9 | 0.485 / 0.659 | 12/12 |
| person | 131/256（51.2%） | 76/131 | person 42、man 34、kite 29、bird 18、vehicle 7、suit 1 | 0.546 / 1.197 | 11/12 |
| stock | 177/365（48.5%） | 対象外 | cattle 101、animal 44、goat 25、sheep 7 | 0.387 / 0.890 | 12/12 |
| 全体 | 2,049/3,765（54.4%） | — | 予測枠は計2,503件 | 0.545 / 1.288 | 103/120 |

同義語表との整合数は辞書への一致件数です。たとえば `airplane-0` の代表画像には実際にヘリコプターが写っており、`airplane-0` と `airplane-1` で `helicopter`、`airplane-2` と `airplane-3` で `airplane` が位置対応しました。鳥の `penguin` は事前の同義語表から漏れており、`car` に対する `land vehicle` は範囲の広い名前です。これらは表の名前と件数から個別に判断できます。ボールの代表画像では台の枠を返しましたが、小さな球のGT15件には対応しませんでした。`stock-3` では対応した38件すべてで `animal` でした。

キャッシュ済みのロードは0.622秒、ロード時のPyTorch割り当て・予約ピークは452.08 / 472 MiBでした。120枚中の最大は627.48 / 684 MiB（予約は約0.72 GB）で、常駐重みを含むPyTorch管理分です。CPUプロセスのRSSはロード直後818.59 MiB、全フレームの処理後2,045.04 MiBでした。

このサンプルでは、SOTの初期候補として使う際に、カテゴリごとの位置再現率と返却名の具体性に差があります。SOT初期化後の成績と個体単位での名前の正解率は、それぞれ追跡評価とクラス付き正解データで確認する項目です。

## Florence-2-base-ftとの比較

[Florence-2-base-ftのネイティブ変換版](https://huggingface.co/florence-community/Florence-2-base-ft/tree/0b03b6f15a4a211370fb204aee4e7dd48887ea37)（0.23B、MIT）を、上と同じ120枚・同じ `<OD>`・同じFP16設定で測定しました。ローカル保存版はGPU評価時にネットワークを切断してロードしました。

```bash
docker compose build vlm-env
docker compose run --rm --no-deps -T --entrypoint python vlm-env \
  -m vlm_env.benchmark_florence_gmot --fine-tuned \
  --images /data/GenericMOT_JPEG_Sequence \
  --track-label-zip /output/gmot40-track_label.zip \
  --output /output/florence2-base-ft-gmot40
```

保存済みのモデルを使う場合、末尾が固定リビジョンのディレクトリをコンテナから参照できる場所に置き、`--local-model` に渡します。例えば `--local-model /data/models/florence-2-base-ft/0b03b6f15a4a211370fb204aee4e7dd48887ea37` を指定します。

| カテゴリ | baseの検出率 | base-ftの検出率 | 中央値 base / base-ft（秒） | p95 base / base-ft（秒） | 予約ピーク base / base-ft（MiB） |
| --- | ---: | ---: | ---: | ---: | ---: |
| airplane | 84.9%（202/238） | 76.9%（183/238） | 0.569 / 0.531 | 0.851 / 0.694 | 680 / 680 |
| ball | 3.5%（15/423） | 6.9%（29/423） | 0.264 / 0.430 | 0.976 / 1.200 | 680 / 682 |
| balloon | 82.4%（408/495） | 78.0%（386/495） | 1.097 / 1.016 | 1.478 / 1.765 | 684 / 684 |
| bird | 50.5%（224/444） | 31.1%（138/444） | 0.638 / 0.408 | 1.274 / 0.724 | 684 / 684 |
| boat | 72.0%（231/321） | 71.3%（229/321） | 0.559 / 0.585 | 1.066 / 0.889 | 684 / 684 |
| car | 52.5%（187/356） | 51.7%（184/356） | 0.453 / 0.498 | 1.052 / 1.999 | 684 / 686 |
| fish | 62.7%（333/531） | 43.3%（230/531） | 0.946 / 0.639 | 1.630 / 1.161 | 684 / 686 |
| insect | 42.0%（141/336） | 23.8%（80/336） | 0.485 / 0.367 | 0.659 / 0.519 | 684 / 686 |
| person | 51.2%（131/256） | 40.6%（104/256） | 0.546 / 0.687 | 1.197 / 1.691 | 684 / 686 |
| stock | 48.5%（177/365） | 43.0%（157/365） | 0.387 / 0.362 | 0.890 / 0.919 | 684 / 686 |
| 全体 | 54.4%（2,049/3,765） | 45.7%（1,720/3,765） | 0.545 / 0.521 | 1.288 / 1.285 | 684 / 686 |

同じIoU 0.5の1対1照合でbaseは9カテゴリで上回りました。base-ftは `ball` で14件多く正解枠を拾いましたが、代表のビリヤード画像では台の1枠（`billiard table`）を返し、球の正解枠15件との対応は0件でした。

base-ftの `insect-0/img1/000081.jpg` は面積0の枠を1件含むため、既存のフレーム単位の検証で無効です。検出率ではこの画像の正解枠を分母に含め、時間とGPUピークは有効な119枚で集計しました。1秒未満で有効な枠を返したのはbaseが103/120枚、base-ftが102/120枚です。GPU割り当てピークは両方627.48 MiB、ロード時の割り当て・予約ピークは両方452.08 / 472 MiBでした。base-ftのロード時間は2.162秒、CPU RSSはロード直後818.95 MiB、処理後2,081.83 MiBでした。baseは事前に記録したキャッシュロード、base-ftはDドライブの保存版からのロードなので、ロード時間は比較値に使いません。

## Moondream 2の対象名指定検出

[Moondream 2の固定版](https://huggingface.co/vikhyatk/moondream2/tree/5d6c926f44e26b07957b0dd315bbedcb4c17a5fe)をRTX 5080で、ネイティブのBF16、量子化なし、単一画像で評価します。モデルカードはApache 2.0と表示しています。実装が別途読み込む [Starmieトークナイザー](https://huggingface.co/moondream/starmie-v1/tree/35192e10a54e36eabe0a7cc57a2c1aab371cafc5)については、配布元にライセンス表示を確認できていません。

同じ120枚に対して、各カテゴリに事前に固定した検索語 `aircraft`、`ball`、`balloon`、`bird`、`boat`、`car`、`fish`、`insect`、`person`、`animal` を `detect(image, object)` に1語ずつ渡します。候補は1枚50件までです。座標を元画像のピクセルに変換して画像内に収め、有限で面積が正の枠をIoU 0.5で照合します。検索語は入力から付けたラベルです。Florenceの `<OD>` は対象名を指定せず検出するため、比較表には入力条件の違いがあります。

フルHDをそのまま読み込みます。内部ではモデルが378×378の全体画像と、アスペクト比に応じた最大12枚の局所クロップを処理します。RTX 5080で画像読込の直前から座標変換の終了までをCUDA同期付きで計測しました。ウォームアップは `stock-3/img1/000001.jpg` で `animal` を3回です。空の検出は完了した推論として時間に含め、再現率では一致0件として扱います。

ローカル保存版を使う例です。`data/models/moondream2/dependencies` には固定版StarmieのHugging Faceキャッシュを置き、`refs/main` をトークナイザーの固定リビジョンに合わせます。別のworktreeから実行する場合は、そのworktreeの `data/` から画像・アノテーション・モデルを参照できるようにしてください。

```bash
docker compose build vlm-env
docker compose run --rm --no-deps -T --entrypoint python \
  -e HF_HOME=/data/models/moondream2/dependencies -e HF_HUB_OFFLINE=1 vlm-env \
  -m vlm_env.benchmark_moondream_gmot \
  --local-model /data/models/moondream2/5d6c926f44e26b07957b0dd315bbedcb4c17a5fe \
  --images /data/GenericMOT_JPEG_Sequence \
  --track-label-zip /output/gmot40-track_label.zip \
  --output /output/moondream2-gmot40
```

`summary.json` と `frames.json` に集計値と生の正規化座標を記録します。`supplemental.json` にはフルHDの `stock-3/img1/000001.jpg` に対する `wolf`・`bison` の各1件指定、一般的な画像質問応答、球の代表画像に対する `billiard ball` 指定も含みます。

### 実測結果

| カテゴリ | base <OD> | Moondream 2 対象名指定 | 中央値 / p95（秒） | 1秒未満 | GPU予約ピーク（MiB） |
| --- | ---: | ---: | ---: | ---: | ---: |
| airplane | 84.9% | 80.3%（191/238） | 1.679 / 2.117 | 1/12 | 4418 |
| ball | 3.5% | 39.2%（166/423） | 2.005 / 4.102 | 0/12 | 4418 |
| balloon | 82.4% | 59.4%（294/495） | 3.104 / 4.399 | 2/12 | 4418 |
| bird | 50.5% | 46.6%（207/444） | 1.623 / 4.180 | 2/12 | 4418 |
| boat | 72.0% | 63.6%（204/321） | 1.521 / 3.160 | 3/12 | 4418 |
| car | 52.5% | 53.4%（190/356） | 1.928 / 3.676 | 0/12 | 4418 |
| fish | 62.7% | 50.3%（267/531） | 1.776 / 4.193 | 3/12 | 4418 |
| insect | 42.0% | 24.4%（82/336） | 0.772 / 1.611 | 7/12 | 4418 |
| person | 51.2% | 49.6%（127/256） | 1.474 / 2.159 | 3/12 | 4418 |
| stock | 48.5% | 61.9%（226/365） | 2.694 / 3.978 | 1/12 | 4418 |
| 全体 | 54.4% | 51.9%（1,954/3,765） | 1.627 / 3.874 | 22/120 | 4418 |

120枚中、空の検出は0枚、上限50件に達したのは15枚でした。無効な予測枠は0件を除外しました。フレーム処理の最大は4.399秒で、GPUのPyTorch割り当て / 予約ピークは4217.53 / 4418 MiB（予約は4.63 GB）でした。ロード時間は13.613秒、ロード時の割り当て / 予約ピークは3680.21 / 3700 MiBです。CPU RSSはロード後835.10 MiB、120枚の処理後1,565.23 MiBでした。

同じ `ball-0/img1/000132.jpg` で、検索語 `ball` は26予測枠・13/15件一致、`billiard ball` は25予測枠・12/15件一致でした。

固定のフルHD画像では、`wolf` と `bison` を別々に指定しても右上の同じオオカミ付近を返しました。この例ではバイソンを指定した枠が対象に合わず、対象名を渡しても位置の確認が必要でした。

## Florence-2-baseの検出向け追加学習版

[neuromorphic-research/florence2-base-0.5b-detection](https://huggingface.co/neuromorphic-research/florence2-base-0.5b-detection/tree/9662902398dd6c74e942548955ec5c440eff08c5)は、Florence-2-base-ftからCOCO検出・グラウンディング・画像質問応答などで追加学習した第三者版です。配布元は約0.23B・MITと記載しています。[Florence-2論文](https://arxiv.org/abs/2311.06242)

既存GMOT-40 CLIに `--detection` を渡すと、同じ120枚・`<OD>`・FP16・ビーム1・最大512生成トークンで測定できます。ウォームアップの無効応答は記録し、本計測を続けます。打ち切りや不正枠のある本計測フレームは、正解枠を再現率の分母に残し、全モデル共通の規則で一致0件として扱います。

```bash
docker compose build vlm-env
docker compose run --rm --no-deps -T --entrypoint python vlm-env \
  -m vlm_env.benchmark_florence_gmot --detection \
  --images /data/GenericMOT_JPEG_Sequence \
  --track-label-zip /output/gmot40-track_label.zip \
  --output /output/florence2-neuromorphic-gmot40
```

オフライン再現は、`--local-model /data/models/florence2-base-0.5b-detection/9662902398dd6c74e942548955ec5c440eff08c5` を追加し、保存した重みと設定を使用します。[Issue #77の比較と採用判断](../../worklog/issues/77/summary.md)
