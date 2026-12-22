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

これはモデルの出力例です。種別や位置を正解データと照合する評価、解像度を変えた比較、量子化した場合の測定は今後の検証項目です。
