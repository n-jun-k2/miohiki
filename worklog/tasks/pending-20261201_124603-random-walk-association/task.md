# 状態空間Random Walkによるアソシエーションの研究・技術調査

## Goal

Random Walkを利用して、DetectionとTrackの対応関係、対象の生成・消滅・未観測状態、および座標を統一的に探索する軽量なアルゴリズムの実現可能性を検討する。

MCMCDAの再実装や改良を直接の目的とせず、関連研究から状態空間の表現方法、状態遷移、探索候補の生成および評価方法を調査する。既存のアソシエーション手法と比較し、Random Walkを採用する必要性および研究価値を明確にした上で、必要最小限のPoCを提案する。本Issueの初期PoC計画はStep 1（単一フレーム、座標固定）に限定し、Step 2/3は拡張条件と実施判断の提案までとする。

Research Questions:
- DetectionとTrackの対応関係および存在状態を、単一の探索状態として表現できるか。
- 少数の状態遷移操作によって、生成・消滅・未検出・対応関係の変更を探索できるか。
- 座標を含めた探索へ段階的に拡張できるか。
- 現在の探索状態や観測情報を利用して、有望な状態遷移を優先できるか。
- Random Walkを利用することで、既存の割当手法では扱いにくい問題に対応できるか。
- 少ない探索回数および計算リソースで、有効な仮説を求められる可能性があるか。

## Context Pointers

- 依頼者提供資料「MCMCDAを参考としたRandom Walk Associationの研究・開発方針」：初期構想・仮説。確定要件として扱わない。
- リポジトリ概要：README.md

優先調査文献:
- Khan, Balch, Dellaert (2005), “MCMC-Based Particle Filtering for Tracking a Variable Number of Interacting Targets”: https://doi.org/10.1109/TPAMI.2005.223
- Oh, Russell, Sastry (2009), “Markov Chain Monte Carlo Data Association for Multi-Target Tracking”: https://doi.org/10.1109/TAC.2009.2012975 ; PDF https://people.eecs.berkeley.edu/~sastry/pubs/Pdfs%20of%202009/OhMarkov2009.pdf
- Zhang, Li, Nevatia (2008), “Global Data Association for Multi-Object Tracking Using Network Flows”: https://doi.org/10.1109/CVPR.2008.4587584
- Zanella (2020), “Informed Proposals for Local MCMC in Discrete Spaces”: https://arxiv.org/abs/1711.07424

発展調査文献（初期PoCに必要な場合のみ詳細調査）:
- Green (1995), Reversible Jump MCMC: https://doi.org/10.1093/biomet/82.4.711
- Oh (2012), Scalable MCMCDA for Wireless Sensor Networks: https://doi.org/10.1155/2012/938521
- Segal & Reid (2013), Latent Data Association: https://doi.org/10.1109/ICCV.2013.361
- Kokkala & Särkkä (2015), Particle MCMC + RBMCDA: https://arxiv.org/abs/1409.8502
- Vo & Vo (2019), Multi-Scan GLMB: https://arxiv.org/abs/1805.10038
- Peixoto (2020), Merge-split MCMC for community detection: https://arxiv.org/abs/2003.07070
- Xia, García-Fernández & Svensson (2024), MCMC Multi-Scan Data Association: https://arxiv.org/abs/2312.03423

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
- 調査・設計提案・PoC計画まで。本Issueではコード実装・実験実行を行わない。

Research Policy:
- Step 1は単一フレームのDetectionと既存Trackを入力し、座標を固定観測として離散Association状態を探索する。対象は対応、新規、未観測、消滅、未割当Detection。Associate/Disassociate、Swap、Birth/RemoveBirth、ChangeExistenceは遷移候補であり、必要最小限にする。
- Step 2はStep 1の結果を受け、座標候補、BBox、対象数、属性等を拡張候補として検討する。離散座標候補から始め、必要時のみ連続座標を扱う。
- Step 3はStep 1の結果を受け、必要な場合に複数フレーム、分割・結合、過去Association修正、Sliding Window等を検討する。Xia et al. (2024), arXiv:2312.03423は、Step 3の時系列拡張に進むか判断する場合の比較候補であり、Step 1 PoCの必須深掘り対象ではない。

## Done When

- [ ] 優先文献から状態空間、状態遷移、評価関数、探索方式を整理し、各記述に出典と根拠箇所、適用限界を示す。
- [ ] Random Walkの必要性と既存手法との差分を整理し、継続判断の条件を示す。
- [ ] 単一フレームの最小状態空間と、対応・生成・消滅・未観測の表現を提案する。
- [ ] 必要最小限の遷移、状態制約、逆操作、到達可能性を整理する。
- [ ] 評価・採用棄却方法を提案し、MCMCと確率的最適化、最良仮説探索と事後分布推定を区別する。
- [ ] 座標および時系列拡張の条件を初期PoCと分けて整理する。
- [ ] 小規模全列挙・既存割当・確率的探索の最小PoC計画を示し、比較条件、探索回数、処理時間、乱数seed、成功率を定義する。
- [ ] 継続・修正・保留の判断基準、未決事項、次段階のIssue案をまとめる。
