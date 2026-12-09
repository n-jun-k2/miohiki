"""独立Zenoh Consumerのstream集計テスト。"""

from __future__ import annotations

import pytest

from zenoh_frame_consumer import summarize_samples


cases = [
    pytest.param(
        "複数streamと欠番重複を分けて集計する",
        [
            {
                "metadata": {
                    "io_env_id": "io-a",
                    "camera_id": "cam-1",
                    "publisher_session_id": "session-a",
                    "frame_seq": 0,
                }
            },
            {
                "metadata": {
                    "io_env_id": "io-a",
                    "camera_id": "cam-1",
                    "publisher_session_id": "session-a",
                    "frame_seq": 2,
                }
            },
            {
                "metadata": {
                    "io_env_id": "io-a",
                    "camera_id": "cam-1",
                    "publisher_session_id": "session-a",
                    "frame_seq": 2,
                }
            },
            {
                "metadata": {
                    "io_env_id": "io-b",
                    "camera_id": "cam-1",
                    "publisher_session_id": "session-b",
                    "frame_seq": 0,
                }
            },
        ],
        {
            "stream_count": 2,
            "streams": {
                "io-a/cam-1/session-a": {
                    "frame_sequences": [0, 2, 2],
                    "duplicate_sequences": [2],
                    "missing_ranges": [{"from": 1, "to": 1}],
                },
                "io-b/cam-1/session-b": {
                    "frame_sequences": [0],
                    "duplicate_sequences": [],
                    "missing_ranges": [],
                },
            },
        },
        id="複数streamと欠番重複を分けて集計する",
    ),
]

invalid_cases = [
    pytest.param(
        "必須metadata fieldがないSampleを除外する",
        [{"metadata": {"io_env_id": "io-a", "frame_seq": 0}}],
        {"stream_count": 0, "streams": {}},
        id="必須metadata fieldがないSampleを除外する",
    ),
    pytest.param(
        "負のframe sequenceを除外する",
        [
            {
                "metadata": {
                    "io_env_id": "io-a",
                    "camera_id": "cam-1",
                    "publisher_session_id": "session-a",
                    "frame_seq": -1,
                }
            }
        ],
        {"stream_count": 0, "streams": {}},
        id="負のframe sequenceを除外する",
    ),
    pytest.param(
        "uint64上限を超えるframe sequenceを除外する",
        [
            {
                "metadata": {
                    "io_env_id": "io-a",
                    "camera_id": "cam-1",
                    "publisher_session_id": "session-a",
                    "frame_seq": 1 << 64,
                }
            }
        ],
        {"stream_count": 0, "streams": {}},
        id="uint64上限を超えるframe sequenceを除外する",
    ),
    pytest.param(
        "bool型frame sequenceを除外する",
        [
            {
                "metadata": {
                    "io_env_id": "io-a",
                    "camera_id": "cam-1",
                    "publisher_session_id": "session-a",
                    "frame_seq": True,
                }
            }
        ],
        {"stream_count": 0, "streams": {}},
        id="bool型frame sequenceを除外する",
    ),
]


@pytest.mark.parametrize("case,samples,expected", cases)
def test_summarize_samples(
    case: str,
    samples: list[dict[str, object]],
    expected: dict[str, object],
) -> None:
    """Sample metadataをstream単位で集計する。

    Args:
        case: 日本語のテストケース名。
        samples: 集計するSample metadata。
        expected: 期待するstream集計。

    Returns:
        なし。
    """
    assert summarize_samples(samples) == expected, case


@pytest.mark.parametrize("case,samples,expected", invalid_cases)
def test_summarize_samples_skips_invalid_metadata(
    case: str,
    samples: list[dict[str, object]],
    expected: dict[str, object],
) -> None:
    """必須項目がないmetadataをstream summaryへ入れない。

    Args:
        case: 日本語のテストケース名。
        samples: 集計するSample metadata。
        expected: 期待するstream集計。

    Returns:
        なし。
    """
    assert summarize_samples(samples) == expected, case
