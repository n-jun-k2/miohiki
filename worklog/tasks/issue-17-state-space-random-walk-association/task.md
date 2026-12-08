# 状態空間Random Walkによるアソシエーションの研究・技術調査

- Issue: #17
- URL: https://github.com/n-jun-k2/miohiki/issues/17
- 取得日時: 2026-12-01 13:32:52 JST
- 同期日時: 2026-12-01 14:12:56 JST

## Goal

Random Walkを利用して、DetectionとTrackの対応関係、対象の生成・消滅・未観測状態、および座標を統一的に探索する軽量なアルゴリズムの実現可能性を検討する。

MCMCDAの再実装や改良を直接の目的とせず、関連研究から状態空間の表現方法、状態遷移、探索候補の生成および評価方法を調査する。既存のアソシエーション手法と比較し、Random Walkを採用する必要性および研究価値を明確にした上で、必要最小限のPoCを提案する。本Issueの初期PoC計画はStep 1（単一フレーム、座標固定）に限定し、Step 2/3は拡張条件と実施判断の提案までとする。

### Research Questions

- DetectionとTrackの対応関係および存在状態を、単一の探索状態として表現できるか。
- 少数の状態遷移操作によって、生成・消滅・未検出・対応関係の変更を探索できるか。
- 座標を含めた探索へ段階的に拡張できるか。
- 現在の探索状態や観測情報を利用して、有望な状態遷移を優先できるか。
- Random Walkを利用することで、既存の割当手法では扱いにくい問題に対応できるか。
- 少ない探索回数および計算リソースで、有効な仮説を求められる可能性があるか。

## Context Pointers

- 依頼者提供資料「MCMCDAを参考としたRandom Walk Associationの研究・開発方針」：初期構想・仮説。確定要件として扱わない。
- リポジトリ概要：README.md

### 優先調査文献

- Khan, Balch, Dellaert (2005), “MCMC-Based Particle Filtering for Tracking a Variable Number of Interacting Targets” — 座標、対象数、存在状態を含む追跡推論の比較候補。https://doi.org/10.1109/TPAMI.2005.223
- Oh, Russell, Sastry (2009), “Markov Chain Monte Carlo Data Association for Multi-Target Tracking” — associationおよび追跡構造の探索。https://doi.org/10.1109/TAC.2009.2012975 、原論文PDF: https://people.eecs.berkeley.edu/~sastry/pubs/Pdfs%20of%202009/OhMarkov2009.pdf
- Zhang, Li, Nevatia (2008), “Global Data Association for Multi-Object Tracking Using Network Flows” — Random Walkを使わない既存手法との比較候補。https://doi.org/10.1109/CVPR.2008.4587584
- Zanella (2020), “Informed Proposals for Local MCMC in Discrete Spaces” — 離散状態における状態情報を利用した提案候補の生成。arXiv:1711.07424: https://arxiv.org/abs/1711.07424

### 発展調査文献

初期PoCの設計に必要な場合のみ詳細を調査する。

- Green (1995), “Reversible Jump Markov Chain Monte Carlo Computation and Bayesian Model Determination”: https://doi.org/10.1093/biomet/82.4.711
- Oh (2012), “A Scalable Multi-Target Tracking Algorithm for Wireless Sensor Networks”: https://doi.org/10.1155/2012/938521
- Segal & Reid (2013), “Latent Data Association: Bayesian Model Selection for Multi-target Tracking”: https://doi.org/10.1109/ICCV.2013.361
- Kokkala & Särkkä (2015), “Combining Particle MCMC with Rao-Blackwellized Monte Carlo Data Association for Parameter Estimation in Multiple Target Tracking”: https://arxiv.org/abs/1409.8502
- Vo & Vo (2019), “A Multi-Scan Labeled Random Finite Set Model for Multi-Object State Estimation”: https://arxiv.org/abs/1805.10038
- Peixoto (2020), “Merge-split Markov chain Monte Carlo for community detection”: https://arxiv.org/abs/2003.07070
- Xia, García-Fernández & Svensson (2024), “Markov Chain Monte Carlo Multi-Scan Data Association for Sets of Trajectories”: https://arxiv.org/abs/2312.03423 — Step 3の時系列拡張に進むか判断する場合の直接比較候補。Step 1の初期PoCで必須の深掘り対象とはしない。

## Constraints

- 追加学習を必要としない方式を対象とする。
- CPUで動作可能な軽量構成を優先する。
- 特定のDetection、SOT、MOTモデルに依存しない。
- 運動モデルやCRWの採用を必須としない。
- MCMCDAの状態遷移操作をすべて導入することを前提としない。
- 厳密なMCMCと確率的な最適化を区別する。
- 最良仮説の探索と事後分布の推定を区別する。
- Random Walkの有効性、新規性、性能向上を前提としない。
- 既存手法で十分に解決可能な場合は、Random Walkの導入を見直す。
- 本Issueでは調査・設計提案・PoC計画までを対象とし、コード実装・実験実行は行わない。

### Research Policy

#### Step 1：離散状態空間の探索

単一フレームのDetectionおよび既存Track情報を入力とする。DetectionおよびTrackの座標は固定された観測情報として利用し、初期段階では座標そのものを探索状態に含めない。

探索対象は、DetectionとTrackの対応関係、新規対象、未観測対象、消滅対象、未割当Detectionとする。単一フレームでは、対応DetectionのないTrackが一時的な未検出か真の消滅かを観測だけから判別できないため、Step 1では両者を明示的な仮説（存在・生存コスト等）として表し、確定したライフサイクル判断として扱わない。必要最小限の状態遷移操作を検討する。

- Associate / Disassociate
- Swap
- Birth / RemoveBirth
- ChangeExistence

上記は候補であり確定仕様ではない。同等の状態をより少ない操作で表現できる場合は簡略化する。

#### Step 2：座標および存在状態の同時探索

Step 1の結果を踏まえ、座標候補、BBoxサイズ、対象数、属性、Detectionおよび予測座標の選択を拡張候補として検討する。まず離散的な座標候補の選択を検討し、必要な場合のみ連続座標の直接探索を提案する。RJMCMCの採用要否は、状態空間と探索目的から判断する。

#### Step 3：時系列への拡張

単一フレームでの検証結果を踏まえ、必要な場合に限り複数フレーム、Trackの分割・結合、過去Associationの修正、Sliding Window、局所的な状態空間探索を検討する。

## Done When

- [ ] 優先文献から状態空間、状態遷移、評価関数、探索方式を整理する。各記述に出典と根拠箇所を示し、対象・前提・今回への適用限界を記録する。
- [ ] Random Walkを利用する必要性と既存手法との差分を整理し、既存手法で十分な場合を含む継続判断の条件を示す。
- [ ] 単一フレームを対象とする最小状態空間を提案し、対応関係と対象の生成・消滅・未観測をどう表現するかを示す。
- [ ] 必要最小限の状態遷移操作を提案し、状態制約、逆操作、到達可能性を整理する。
- [ ] 仮説評価と採用・棄却方式を提案し、厳密なMCMCと確率的な最適化、および最良仮説探索と事後分布推定の違いを説明する。
- [ ] Step 2の座標探索とStep 3の時系列探索への拡張条件を整理し、初期PoCの対象範囲と区別する。
- [ ] 小規模な全列挙、確率的探索、および適用条件を満たす既存割当ベースラインを比較する最小PoC計画を提示する。1対1の加法的割当コストと未割当・誕生コストで表せる場合はHungarian法（ダミー割当を含む）を候補とし、必要に応じて最小費用流等を選ぶ条件を示す。同一の評価関数・制約で比較し、探索回数、処理時間、乱数seed、最適解到達率などを定義する。
- [ ] 研究を継続・修正・保留する判断基準、技術的課題、未決事項、次段階の研究・実装Issue案をまとめる。
