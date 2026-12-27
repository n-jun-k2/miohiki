"""GMOT-40の抽出・対応数・予測名の集計を検証する。"""

from vlm_env.benchmark_florence_gmot import (
    intersection_over_union,
    label_kind,
    match_boxes,
    sample_quartiles,
    summarize,
)


def test_quartiles_use_zero_based_frames() -> None:
    """フレーム範囲の終点を分母とし別々の時点を選ぶ。"""
    assert sample_quartiles(101) == [25, 50, 75]
    assert sample_quartiles(6) == [1, 2, 3]


def test_matching_recovers_two_matches_instead_of_greedy_one() -> None:
    """共通候補を付け替えると2件対応し、予測を使い回さない。"""
    targets = [(0, 0, 10, 10), (3, 0, 13, 10)]
    predictions = [(1, 0, 11, 10), (0, 0, 7, 10)]
    matches = match_boxes(targets, predictions)
    assert [(match.target_index, match.prediction_index) for match in matches] == [(0, 1), (1, 0)]
    assert len(match_boxes(targets, predictions[:1])) == 1


def test_matching_includes_iou_threshold() -> None:
    """IoUがちょうど0.5の枠も対応に含める。"""
    assert intersection_over_union((0, 0, 10, 10), (0, 0, 5, 10)) == 0.5
    assert len(match_boxes([(0, 0, 10, 10)], [(0, 0, 5, 10)])) == 1
    assert match_boxes([(0, 0, 10, 10)], [(0, 0, 4, 10)]) == []


def test_category_alias_does_not_promote_generic_or_unscored_names() -> None:
    """同義語・上位語・別カテゴリ・未採点のstock名を区別する。"""
    assert label_kind("balloon", " HOT-AIR  BALLOON ") == "category_compatible"
    assert label_kind("bird", "animal") == "generic"
    assert label_kind("boat", "airplane") == "other"
    assert label_kind("stock", "wolf") == "not_scored"


def test_invalid_prediction_keeps_ground_truth_in_denominator() -> None:
    """無効フレームでも対象枠を集計し、有効試行の時間からは外す。"""
    records = [{"category": "fish", "targets": [{}, {}], "frame": None, "matches": []}]
    summary = summarize(records, [])
    assert summary["frames"] == 1
    assert summary["valid_frames"] == 0
    assert summary["ground_truth_boxes"] == 2
    assert summary["matched_boxes"] == 0
    assert summary["latency"] is None
