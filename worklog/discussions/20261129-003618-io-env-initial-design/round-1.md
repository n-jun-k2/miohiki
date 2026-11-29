# Round 1

- requirements_analyst（実施）: 動画入力、1入力1 IO、非同期表示、模擬 MOT 1対1、表示の有無等はユーザー指定。Zenoh は候補。結果の有効性、EOF、実機設定の保証等は未決。出典: 指示、現行要件、Zenoh PoC。
- software_architect（実施）: 独立取得と容量1の最新値、画像と番号の一貫した共有、Zenoh Query / Queryable を候補に提案。PNG の性能や実機は未検証。出典: `src/common/zenoh_frames.py`、Zenoh PoC 記録。
- critical_reviewer（実施）: 未決の有効性・異常・停止条件、共有画像への描画の危険、異なる2組の混線確認を指摘。出典: 要件と既存コード。
