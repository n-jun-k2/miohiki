# Issue #77 — SOT候補を出すVLMの比較と採用判断

[Issue #77](https://github.com/n-jun-k2/miohiki/issues/77) · [検証PR #85](https://github.com/n-jun-k2/miohiki/pull/85) · [計測の再現手順](../../../src/vlm_env/README.md#florence-2-baseの検出向け追加学習版) · [最新フレームを使う構成](../../../docs/architecture/vlm-assisted-multi-sot-proposal.md)

## 結論

**このプロジェクトのSOT初期化・再検出・位置補正に使う第1候補は Florence-2-base（MIT）の `<OD>` とする。** 対象名が事前に決まっていない画像から位置候補を出す用途で、共通の `<OD>` 設定を使った3モデルの中で位置再現率が最も高く、120枚すべてで有効なBBOXを返した。1秒未満で有効な結果を返せた枚数も今回の4モデルで最多だった。追加学習版の有効結果の中央値は短かったが、正解枠の見落とし、無効結果、およびp95が増えた。

想定する使い方は、各処理が実行可能になった時点で最新フレームを取得し、VLMのBBOX候補をSOTの状態と対応付ける構成。SOTの停止・再初期化は対応付けと追跡状態を踏まえて判定する。球ではbaseの再現率が3.5%だった。球など追跡対象が事前に決まる用途では対象名指定のMoondream 2が候補になる。試験したBF16版のGPU予約ピークは約4.63 GBで、2〜3 GBの目安を超えた。

## 検証条件

GMOT-40の40系列から、25・50・75%地点の計120枚を使用した。4モデルの記録を照合し、画像の相対パス、抽出位置、全3,765件の正解枠が一致した。位置再現率はIoU 0.5以上の最大1対1対応で評価した。正解枠は追跡対象に限定されており、モデルが返した名前の正解率や未対応候補の適合率はこの集計に含まれない。[GMOT-40論文](https://openaccess.thecvf.com/content/CVPR2021/papers/Bai_GMOT-40_A_Benchmark_for_Generic_Multiple_Object_Tracking_CVPR_2021_paper.pdf)

Florence系の条件はRTX 5080、WSL2 Docker、PyTorch 2.7.1+cu128、Transformers 4.57.6、FP16、`<OD>`、内部768×768、ビーム1、最大512生成トークン。計測はJPEG読込の直前から座標をCPU上で取得するまで。3回のウォームアップ、ロード、描画、保存は表の計測区間に含めていない。Moondream 2はBF16でカテゴリ名を入力した検出の結果。

[検出向け追加学習版の固定リビジョン](https://huggingface.co/neuromorphic-research/florence2-base-0.5b-detection/tree/9662902398dd6c74e942548955ec5c440eff08c5)は、Florence-2-base-ftをベースにCOCO、RefCOCO系などで追加学習した約0.23Bのモデルで、配布元のカードはMITと記載している。保存先は `data/models/florence2-base-0.5b-detection/9662902398dd6c74e942548955ec5c440eff08c5`。重みのSHA-256は `748caf75da5e2e2dcc425e6410d2451fcef9e927b51cf6e920b41bd1484804fd`。今回のGMOT-40評価は、配布元が記載するCOCO評価と対象・指標・生成設定が異なる。[Florence-2論文](https://arxiv.org/abs/2311.06242)

## 実測比較

| モデル | 位置再現率 | 有効結果 | 1秒未満で有効 | 中央値 / p95（秒） | GPU割り当て / 予約ピーク（MiB） |
| --- | ---: | ---: | ---: | ---: | ---: |
| Florence-2-base | 54.4%（2,049/3,765） | 120/120 | 103/120 | 0.545 / 1.288 | 627.48 / 684 |
| Florence-2-base-ft | 45.7%（1,720/3,765） | 119/120 | 102/120 | 0.521 / 1.285 | 627.48 / 686 |
| 検出向け追加学習版 | 15.9%（600/3,765） | 97/120 | 81/120 | 0.289 / 2.062 | 627.48 / 692 |
| Moondream 2 | 51.9%（1,954/3,765） | 120/120 | 22/120 | 1.627 / 3.874 | 4217.53 / 4418 |

時間とGPUメモリの表は有効結果で集計した。追加学習版の無効23枚は、生成上限到達14枚、範囲外または空の矩形8枚、空の出力またはラベル数と枠数の不一致1枚。無効フレームも再現率と1秒未満で有効な結果の分母に含めた。無効応答までの経過時間も含む全120試行の中央値は0.401秒、p95は3.382秒。ウォームアップの固定フルHD画像は3回とも512トークン上限に到達した。

追加学習版のロードは2.153秒、ロード時のPyTorch割り当て / 予約ピークは452.08 / 472 MiB。CPU RSSはロード直後1,183.11 MiB、120枚の処理後2,087.76 MiB。有効フレームのGPU予約ピークは692 MiB（約0.73 GB）。

### カテゴリ別

| カテゴリ | base | base-ft | 検出向け追加学習版 | Moondream 2 | 追加学習版の有効結果 | 追加学習版の中央値 / p95（秒） |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| airplane | 84.9% | 76.9% | 52.9%（126/238） | 80.3% | 12/12 | 1.155 / 2.354 |
| ball | 3.5% | 6.9% | 0.0%（0/423） | 39.2% | 8/12 | 0.224 / 0.657 |
| balloon | 82.4% | 78.0% | 18.2%（90/495） | 59.4% | 12/12 | 0.289 / 0.930 |
| bird | 50.5% | 31.1% | 14.9%（66/444） | 46.6% | 10/12 | 0.259 / 0.616 |
| boat | 72.0% | 71.3% | 11.8%（38/321） | 63.6% | 6/12 | 0.661 / 1.379 |
| car | 52.5% | 51.7% | 5.1%（18/356） | 53.4% | 4/12 | 0.907 / 2.897 |
| fish | 62.7% | 43.3% | 24.3%（129/531） | 50.3% | 12/12 | 0.425 / 1.228 |
| insect | 42.0% | 23.8% | 12.2%（41/336） | 24.4% | 12/12 | 0.202 / 0.380 |
| person | 51.2% | 40.6% | 8.2%（21/256） | 49.6% | 10/12 | 0.260 / 2.363 |
| stock | 48.5% | 43.0% | 19.5%（71/365） | 61.9% | 11/12 | 0.294 / 1.631 |

### 固定フルHD画像での補足

`stock-3/img1/000001.jpg` の `<OD>` を配布元の推奨設定（BF16・ビーム3・最大1,024トークン）で1回実行すると、533トークンで完了し、検証を通る89枠を返した。処理時間は7.751秒。BF16・ビーム1・最大512トークンでは92トークンで終了したが、面積0の枠を含み無効だった。推奨設定の確認はこの1枚に限り、89枠の正しさと別フレームへの一般化は未評価。

同じ固定画像で `<MORE_DETAILED_CAPTION>` は雪上の動物の群れを記述した。対象名指定では `<OPEN_VOCABULARY_DETECTION>bison` が `[1275, 349, 1427, 496]` の1枠を返し、`<OPEN_VOCABULARY_DETECTION>wolf` は点が2つしかない出力で有効なBBOXを返さなかった。これらの補足応答は120枚の表から外した。

### 確認済みの範囲

- 同一入力・同一GTの位置再現率と有効結果、待ち時間、PyTorch CUDAメモリを比較。既存VLMコンテナのpytest 25件とVLMイメージのビルドを確認。
- 動画接続後のSOT初期化・復帰・誤停止や、SOTとVLMを同じGPUで動かした場合の遅延は未評価。今回の選定は単体プロファイルの範囲で行った。
- 既存の証拠画像と条件は、[base](https://github.com/n-jun-k2/miohiki/pull/85#issuecomment-8120741443)、[base-ft](https://github.com/n-jun-k2/miohiki/pull/85#issuecomment-8121175489)、[Moondream 2](https://github.com/n-jun-k2/miohiki/pull/85#issuecomment-8121329313)を参照。

## SmolVLM2-500Mの状況把握をフルHD画像1枚で検証

[SmolVLM2-500M-Video-Instructの固定版](https://huggingface.co/HuggingFaceTB/SmolVLM2-500M-Video-Instruct/tree/4cde9d208e19519c36917aa170fffc7e381aa0ad)（Apache 2.0）を、PR #85と同じ `stock-3/img1/000001.jpg`（1920×1080、SHA-256 `d0eab4501d2e5cbd907105774d2e3bb04d6853d19f49965f5dafab2060ad5811`）で評価しました。出典は [GMOT-40（Bai et al., CVPR 2021）](https://spritea.github.io/GMOT40/)、[CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/)です。

![検証入力 stock-3/img1/000001.jpg](https://github.com/user-attachments/assets/ddd2cf6a-27e3-4323-a116-11d5ebb20392)

#### 処理時間とGPUメモリ

RTX 5080、WSL2 Docker、PyTorch 2.7.1+cu128、Transformers 4.57.6、BF16・量子化なし、SDPA、ビーム1、最大128生成トークン。モデルロード後のJPEG読み込み直前から、前処理・GPU転送・生成・CPU上での応答テキスト取得とCUDA同期までを測定しました。入力は元のフルHD JPEGで、プロセッサー出力は512×512の画像テンソル13枚でした。同じJPEG・複合質問で、初回の後に3回ウォームアップし10回計測しました。

| 区間 | 時間 | PyTorch CUDAピーク（割り当て / 予約） |
| --- | ---: | ---: |
| ローカルモデルとプロセッサーのロード | 4.360秒 | 988.42 / 1,012 MiB |
| ロード後の最初の1回 | 1.347秒 | 1,352.36 / 1,496 MiB |
| 複合質問のウォーム計測10回 | 中央値0.586秒、p95 0.751秒、10/10回が1秒未満 | 1,352.36 / 1,574 MiB |
| 遮蔽だけを質問（1回） | 0.514秒 | 1,352.36 / 1,574 MiB |
| 写っている対象だけを質問（1回） | 1.818秒 | 1,352.35 / 1,574 MiB |
| 密集だけを質問（1回） | 1.316秒 | 1,352.35 / 1,574 MiB |

p95は10試行のnearest-rank値で、今回の最大値と同じです。ウォーム計測のGPU予約ピークは約1.65 GB（十進）でした。CPU RSSはロード直後844.62 MiB、全質問の処理後2,119.77 MiBです。

#### 実際のプロンプトと応答

**複合質問**

> Describe only what you can see in this image. Answer in three short lines labeled Objects, Crowding, and Occlusion. Name the visible groups and their approximate locations. Say which group is more tightly packed, if any. For occlusion, say whether any objects partly hide others and give a visible example, or say uncertain.

**応答** The group of wolves is more tightly packed.

**対象**

> What kinds of animals are visible, and where is each kind in the image? Describe only what is visible.

**応答** There are several wolves and bison in the image. The wolves are scattered throughout the scene, with some closer to the foreground and others further back. The bison are scattered in the middle of the image, with some closer to the foreground and others further back.

**密集**

> Which part of the image contains the most tightly grouped animals? Give the location and say what animals they are.

**応答** The part of the image that contains the most tightly grouped animals is the left side. The animals are a group of wolves and a herd of bison.

**遮蔽**

> Look for overlap between individual subjects. In one or two sentences, say where in the image one subject hides part of another and what part is hidden. If you cannot see a concrete example, answer uncertain. Do not guess what is entirely hidden.

**応答** The wolf is hiding behind the bison.

#### 画像と照合した結果

- **対象名**。対象だけを尋ねると `wolves` と `bison` の両方を挙げました。バイソンの群れを中央に散在すると説明しましたが、目視では右側に固まっています。
- **密集**。複合質問ではオオカミの方が密集、密集だけの質問では画面左が最も密集と回答しました。画像では右側の大型個体が互いに近接し、左から中央のオオカミ様の個体は比較的離れています。
- **遮蔽**。遮蔽だけの質問にはオオカミがバイソンの後ろに隠れていると答えましたが、位置や隠れた部位を示せず、画像から確認できる根拠は得られませんでした。目視で確認しやすい遮蔽は、右側の大型個体同士で輪郭が重なっている箇所です。
- 10回の複合質問はすべて同じ短い応答で、指定した3項目は揃いませんでした。この反復は1枚の処理時間を測るもので、認識性能は1枚に対する目視評価です。

**この入力では、対象名の補助には使えます。密集や遮蔽の判定をSOTの補正・停止判断に使う根拠は得られませんでした。**

#### 再現情報

[単一画像の計測スクリプト](benchmark_smolvlm2.py)を既存のVLM用イメージを元にしたDocker内で実行しました。既存イメージからは `num2words==0.5.14` とその依存 `docopt==0.6.2` を追加しています。推論コンテナはネットワークを無効にし、`--model` に `data/models/smolvlm2-500m-video-instruct/4cde9d208e19519c36917aa170fffc7e381aa0ad` のスナップショットを指定しました。`--image` に上記JPEG、`--output` に書き込み可能なJSONパスを渡すと全測定値と応答を記録できます。ローカルの実測ログは検証worktreeの `data/output/smolvlm2-stock/results-with-probes.json` です。

## InternVL3-1Bの定期検証

[InternVL3-1B固定版](https://huggingface.co/OpenGVLab/InternVL3-1B/tree/4415a3b810e636d11dfa86b0e9ba40bb00535aa8)（約1B、重みのモデルカードはApache 2.0、配布元プロジェクトコードはMIT）をRTX 5080で実測しました。推論はWSL2 Docker、PyTorch 2.7.1+cu128、Transformers 4.57.6、BF16、量子化なし、サンプリングなし、ビーム1、最大128生成トークンです。[論文](https://arxiv.org/abs/2504.10479) · [座標仕様](https://internvl.readthedocs.io/en/latest/get_started/chat_data_format.html)

入力はPR #85と同じGMOT-40の `stock-3/img1/000001.jpg`（1920×1080、SHA-256 `d0eab4501d2e5cbd907105774d2e3bb04d6853d19f49965f5dafab2060ad5811`）です。フルHD JPEGを読み込み、局所タイル上限6として、実際には448×448の2枚と全体のサムネイル1枚を使用しました。出典は [GMOT-40（Bai et al., CVPR 2021）](https://spritea.github.io/GMOT40/)、[CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/)です。

![GMOT-40の評価入力](https://github.com/user-attachments/assets/ddd2cf6a-27e3-4323-a116-11d5ebb20392)

### 実測

| 項目 | 全体時間 | 前処理後のchat時間 | PyTorch GPU割り当て / 予約ピーク |
| --- | ---: | ---: | ---: |
| ローカルのモデル・トークナイザーのロード | 6.515秒 | — | 1,800.05 / 1,872 MiB |
| ロード後の初回・自由記述 | 2.320秒 | 2.245秒 | 2,040.29 / 2,164 MiB |
| 自由記述・3回の中央値 | 1.493秒 | 1.446秒 | 2,040.29 / 2,164 MiB |
| オオカミ指定・3回の中央値 | 1.484秒 | 1.299秒 | 2,040.29 / 2,164 MiB |
| バイソン指定・3回の中央値 | 1.278秒 | 1.241秒 | 2,040.29 / 2,164 MiB |

全体時間は画像読み込みからテキスト取得と座標検証までです。chat区間にはトークン化・生成・デコードを含みます。描画と保存は計測外です。CPU RSSはロード直後877.41 MiB、全測定後2,096.10 MiB。GPU予約ピークは2,164 MiB（約2.27 GB、十進）で、ウォーム9試行はいずれも1秒を超えました。反復は同一画像で、速度や認識の外部検証は行っていません。

### プロンプトと応答

**プロンプトと応答（自由記述）**

```text
<image>
List the visible objects, their approximate positions, and distinguishing appearance. Answer in three short bullets.

- Wolves: scattered across the snow, some walking, some standing.
- Bison: gathered in groups, some walking, some standing.
- Snow: covering the ground, with tracks visible.
```

**プロンプトと応答（オオカミ）**

```text
<image>
Please provide the bounding box coordinates of the region this sentence describes: <ref>one wolf standing on the left side of the image</ref>

<ref>one wolf standing on the left side of the image</ref><box>[[43, 430, 1000, 731]]</box>
```

**プロンプトと応答（バイソン）**

```text
<image>
Please provide the bounding box coordinates of the region this sentence describes: <ref>one bison near the front of the herd on the right side</ref>

<ref>one bison near the front of the herd on the right side</ref><box>[[802, 543, 992, 681]]</box>
```

座標は公式仕様に沿って各軸0〜1000のxyxyを元画像の幅・高さで戻しました。

| 検索語 | 正規化xyxy | 元画像のxyxy（px） |
| --- | --- | --- |
| オオカミ | [43, 430, 1000, 731] | [82.56, 464.40, 1920.00, 789.48] |
| バイソン | [802, 543, 992, 681] | [1539.84, 586.44, 1904.64, 735.48] |

自由記述はオオカミとバイソンの両群、雪面の足跡を挙げました。BBOXは両質問とも座標形式として有効でしたが、オオカミの枠は画面の広い範囲にまたがり、バイソンの枠も複数個体を含みました。この1枚では個体単位のSOT初期化に使う根拠は得られず、Florence-2-baseを第一候補とする判断を維持します。画像中の「Query」ラベルは入力の検索語です。

予測画像はPR #85の画像付きコメントに掲載します。

### 再現

[計測スクリプト](benchmark_internvl3.py)を既存 `vlm_env` イメージに `einops==0.8.1` と `timm==1.0.22` を追加したDockerイメージで実行しました。計測時はネットワークを無効にし、`--model` に固定版スナップショット、`--image` に上記JPEG、`--output` に書き込み可能なフォルダを指定します。実測環境のイメージ名は `miohiki-internvl3-probe:local`、出力は検証worktreeの `data/output/internvl3-stock/results.json` と `internvl3-bbox.png` です。
