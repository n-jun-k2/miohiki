"""Florence-2の座標と1秒判定を検証する。"""

from dataclasses import replace

import pytest

from vlm_env.benchmark_florence import (
    Detection,
    FrameResult,
    compact_location_tokens,
    validate_detections,
    warm_statistics,
)


DETECTION_CASES = [
    ("元画像の端を含む有効な枠", [[0.0, 0.0, 1920.0, 1080.0]], ["animal"], True),
    ("枠がない", [], [], False),
    ("ラベル数と枠の数が異なる", [[0, 0, 20, 20]], [], False),
    ("画像の外", [[0, 0, 1921, 20]], ["animal"], False),
    ("非有限値", [[0, 0, float("inf"), 20]], ["animal"], False),
    ("空の矩形", [[10, 10, 10, 20]], ["animal"], False),
]


@pytest.mark.parametrize(
    "case, boxes, labels, valid",
    DETECTION_CASES,
    ids=[case[0] for case in DETECTION_CASES],
)
def test_validate_detections(
    case: str, boxes: list[list[float]], labels: list[str], valid: bool,
) -> None:
    """描画に使える予測だけを有効とする。

    Args:
        case: ケース名
        boxes: モデルの予測枠
        labels: モデルのラベル
        valid: 有効な出力として認めるか
    Returns: なし
    """
    parsed = {"<OD>": {"bboxes": boxes, "labels": labels}}
    if valid:
        assert validate_detections(parsed, 1920, 1080) == [
            Detection("animal", (0.0, 0.0, 1920.0, 1080.0))
        ], case
    else:
        with pytest.raises(ValueError):
            validate_detections(parsed, 1920, 1080)


def test_warm_statistics_excludes_exactly_one_second() -> None:
    """ちょうど1秒の試行を1秒未満に数えず、nearest-rank p95を返す。

    Args: なし
    Returns: なし
    """
    trial = FrameResult(0.5, 1920, 1080, 768, 768, "raw", 25, [], 600.0, 800.0)
    trials = [trial, replace(trial, elapsed_seconds=1.0), replace(trial, elapsed_seconds=1.5)]
    assert warm_statistics(trials) == {
        "trials": 3, "p50_seconds": 1.0, "p95_seconds": 1.5,
        "max_seconds": 1.5, "under_one_second": 1,
    }


def test_compact_location_tokens_preserves_labels_and_numbers() -> None:
    """公式パーサーに渡す座標タグ間の空白だけを取り除く。

    Args: なし
    Returns: なし
    """
    assert compact_location_tokens("wild animal <loc_11> <loc_22>\n<loc_33> <loc_44> bird") == (
        "wild animal<loc_11><loc_22><loc_33><loc_44> bird"
    )
