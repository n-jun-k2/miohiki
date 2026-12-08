# 追加文献を含むRandom Walk Association研究案の議論

- 日時: 2026-12-01 12:57 JST
- 状態: 提案（未承認、Issue起票前）
- 議題: ユーザー提供の追加8文献を研究Issue案に取り込み、MCMCDAに対する位置づけ、議論範囲、PoC計画のDone Whenを適切に定める。
- 対象: ../issue-draft.md と ../task.md

## Round 1 — 独立検討

### mot_researcher

- 8文献をMOTとの直接性で層別する。Xia et al. (2023; 2024改訂) のarXiv:2312.03423は、軌跡集合のoffline multi-scan MCMC associationとして、提示文献中で最も近い比較候補。
- Oh (2012)はWSNのスーパーノード/track-group構成によるMCMCDA系スケーラブル追跡。WSNの通信・センサー前提を映像MOTへ直移転しない。
- Segal & Reid (2013)はlatent associationとtrack数選択を一体で扱うMOTの別推論方式。Kokkala & SärkkäはRBMCDA+Particle MCMC、Vo & Voはmulti-scan GLMB系、直接MOTに関連するが推論目的・構造が異なる。
- Green/Stephens/Peixotoは可変次元やmerge-splitに関する一般理論・隣接分野。MOT性能の証拠ではなく提案設計の参考として扱う。
- 出典: https://arxiv.org/abs/2312.03423 ; https://journals.sagepub.com/doi/full/10.1155/2012/938521 ; https://openaccess.thecvf.com/content_iccv_2013/papers/Segal_Latent_Data_Association_2013_ICCV_paper.pdf ; https://arxiv.org/abs/1409.8502 ; https://arxiv.org/abs/1805.10038 ; https://academic.oup.com/biomet/article-abstract/82/4/711/252058 ; https://stephenslab.uchicago.edu/assets/papers/Stephens2000c.pdf ; https://arxiv.org/abs/2003.07070

### algorithm_engineer

- Track数の変化だけなら離散関連付け状態上の通常MHで扱える可能性があり、RJMCMCが必須とは限らない。状態にtrackごとの連続潜在量も含め、その次元が変わるときにRJMCMC等のdimension matchingが問題になる。
- Birth/Death/Split/Merge等では操作と対象の選択確率を含む前向き・逆向き提案確率、Track IDの同値表現、同一状態に至る複数経路を考える。
- Issueでは全8件の関連性マップと、優先対象の深掘りを分ける。PoCではposterior samplingとbest-score heuristicの評価を混同しない。
- Vo & Vo (2018) はGLMB multi-scanの推論実装にGibbs samplingを使う点を区別する。
- 出典: https://academic.oup.com/biomet/article-abstract/82/4/711/252058 ; https://arxiv.org/abs/2312.03423 ; https://arxiv.org/abs/1805.10038

### evaluation_specialist

- 小規模人工系列で全状態列挙可能なケースを設ける案を提案。全列挙は状態到達性・posterior/最適値の検算用とし、研究Issueでは計画まで、実施は別工程にする。
- 事後分布サンプラーを目的とする場合は小規模のposterior確率/周辺確率との一致を評価し、最良状態探索ならMAP gap・budget内到達率・seed間変動を評価する。
- Hungarian法はフレーム単位一対一割当の限定的比較にし、全期間軌跡目的と直接順位付けしない。モデル、スコア、ゲーティング、計算予算の整合条件をPoC計画に記す。
- 出典: https://arxiv.org/abs/2312.03423 ; https://openaccess.thecvf.com/content_iccv_2013/papers/Segal_Latent_Data_Association_2013_ICCV_paper.pdf

## Round 2 — 相互レビューと反論

- 3役が互いの主張をレビュー。合意: RJMCMCはTrack数変化だけでは必須でない。MHの提案核で操作/対象選択、前後確率を適切に含める。小規模全列挙はPoC計画上の検算であり、実装・実験実行をDone Whenにしない。
- 同一追跡構造への複数の提案経路は、経路の確率質量が提案核 q(x'|x) に正しく表現されるべき論点。機械的に「経路確率を別途足す」と断定せず、定義する提案分布に応じて扱う。
- 文献の分類はMOT問題への直接性とMCMC/推論方式を別軸で示す。Vo & Voを単純に「非MCMC」と分類するのは誤り。GLMB multi-scan posterior再帰に対し、高次元割当て実装でGibbs samplerを使用する。
- arXiv:2312.03423 は提示された文献群の中で最も近い、と限定する。全関連研究中で最も近いとは主張しない。
- Oh (2012) はWSNのsupernode/track-groupを用いる階層型スケーラブル追跡と表す。WSN前提を明示し、MOT一般への性能主張には移さない。
- PoCのHungarian比較は、同一目的スコア等を定義できる条件で限定。目的関数が違えば結果を直接順位付けしない。
- Green/Stephens/Peixotoは全件深掘りをDone Whenにしない。8件すべてを短い関連性マップに載せ、構想との距離に応じて深掘り対象を絞る。

## Round 3 — 再検討

- 各担当はRound 2の指摘を踏まえ再検討。上記の修正を採用。不同意は残らなかった。
- 未決事項は、(1) posterior samplingかbest-score探索か、(2) online sliding windowかoffline multi-scanか、(3) 連続状態を探索状態に含めるか固定・周辺化するか。いずれもIssueで確定要件化せず調査対象とする。

## 統合案

- 提示8文献すべての題目、問題対象、推論方式、今回との接点と移転限界を簡潔に地図化し、直接比較する文献と方法論参考を選ぶ。
- MCMCDA原論文と提示文献内の近接MOT研究の状態表現・track数・multi-scan/online・探索の差を比較する。
- 離散のassociation状態と連続次元が変わる潜在状態を区別し、通常MH/RJMCMC等の条件を調査。提案確率、逆遷移、ID対称性、到達可能性を整理する。
- PoC計画では小規模全列挙、同目的で比較可能なbaseline、探索予算、複数seedを含める。posterior samplingとbest-score heuristicの評価は別にする。
- 今回は調査・設計案・PoC計画まで。実装・実験実行は含めない。

## Final critical review

- 担当: critical_reviewer
- 結果: Critical指摘なし。Warning/修正提案を統合。
- 修正提案: (1) arXiv:2312.03423の近さは「提示文献内で」と限定、(2) Vo & Vo (2018)はGLMBとGibbs samplingの役割を区別、(3) Hungarian法は同じ目的・スコアで比較可能な場合のみ、(4) 全列挙はPoC計画中の検算方法に限定し、分布サンプリングと最良解探索の評価を分ける。統合案へ反映済み。

## 一次資料

- Green (1995), Biometrika: https://academic.oup.com/biomet/article-abstract/82/4/711/252058
- Stephens (2000), Annals of Statistics: https://stephenslab.uchicago.edu/assets/papers/Stephens2000c.pdf
- Peixoto (2020), arXiv:2003.07070: https://arxiv.org/abs/2003.07070
- Oh (2012), SAGE: https://journals.sagepub.com/doi/full/10.1155/2012/938521
- Segal & Reid (2013), ICCV: https://openaccess.thecvf.com/content_iccv_2013/papers/Segal_Latent_Data_Association_2013_ICCV_paper.pdf
- Kokkala & Särkkä, arXiv:1409.8502: https://arxiv.org/abs/1409.8502
- Vo & Vo, arXiv:1805.10038: https://arxiv.org/abs/1805.10038
- Xia et al., arXiv:2312.03423: https://arxiv.org/abs/2312.03423
