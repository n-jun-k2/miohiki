"""画像推論CLIの引数解釈を検証する。"""

import pytest

from vlm_env.infer_image import (
    DefaultMaxNewTokens,
    DefaultModel,
    Quantization,
    build_parser,
    parse_grounding_output,
)


CASES = [
    (
        "既定モデルと生成長を使う",
        ["--image", "image.jpg", "--prompt", "画像を説明してください"],
        DefaultModel.QWEN3_VL_2B_INSTRUCT,
        DefaultMaxNewTokens.VALUE,
        Quantization.NONE,
        None,
        False,
    ),
    (
        "モデルと生成長と4bit量子化を指定する",
        [
            "--image",
            "image.png",
            "--prompt",
            "赤い物体を数えてください",
            "--model",
            "Qwen/custom-model",
            "--max-new-tokens",
            "64",
            "--quantization",
            "nf4",
            "--revision",
            "example-revision",
            "--greedy",
        ],
        "Qwen/custom-model",
        64,
        Quantization.NF4,
        "example-revision",
        True,
    ),
]


@pytest.mark.parametrize(
    "case, arguments, expected_model, expected_max_new_tokens, expected_quantization, expected_revision, expected_greedy",
    CASES,
    ids=[case[0] for case in CASES],
)
def test_build_parser_reads_inference_options(
    case: str,
    arguments: list[str],
    expected_model: str,
    expected_max_new_tokens: int,
    expected_quantization: Quantization,
    expected_revision: str | None,
    expected_greedy: bool,
) -> None:
    """必須引数と任意のモデル設定を解析する。

    Args:
        case: ケースの説明
        arguments: CLI引数
        expected_model: 期待するモデルID
        expected_max_new_tokens: 期待する最大生成トークン数
        expected_quantization: 期待する量子化方式
        expected_revision: 期待するモデルの版
        expected_greedy: 期待するサンプリング無効化の設定
    Returns: なし
    """
    parsed = build_parser().parse_args(arguments)

    assert parsed.image.name in {"image.jpg", "image.png"}, case
    assert parsed.prompt, case
    assert parsed.model == expected_model, case
    assert parsed.max_new_tokens == expected_max_new_tokens, case
    assert parsed.quantization == expected_quantization, case
    assert parsed.revision == expected_revision, case
    assert parsed.greedy is expected_greedy, case


def test_build_parser_requires_image_and_prompt() -> None:
    """画像とプロンプトを省略すると引数エラーにする。

    Args: なし
    Returns: なし
    """
    with pytest.raises(SystemExit):
        build_parser().parse_args([])


GROUNDING_CASES = [
    ("コードブロック内の座標", '```json\n[{"label":"wolf","bbox_2d":[12,34,56,78]}]\n```', [("wolf", (12, 34, 56, 78))]),
    ("検出なし", "[]", []),
    ("途中で切れたJSON", '[{"label":"wolf","bbox_2d":[12,34', None),
    ("右下が画像の範囲外", '[{"label":"wolf","bbox_2d":[12,34,1001,78]}]', None),
    ("左上と右下が逆", '[{"label":"wolf","bbox_2d":[56,78,12,34]}]', None),
    (
        "同じ値の重複キー",
        '[{"label":"wolf","bbox_2d":[12,34,56,78],"label":"wolf"}]',
        [("wolf", (12, 34, 56, 78))],
    ),
    (
        "異なる値の重複キー",
        '[{"label":"wolf","bbox_2d":[12,34,56,78],"label":"bison"}]',
        None,
    ),
]


@pytest.mark.parametrize(
    "case, output, expected", GROUNDING_CASES,
    ids=[case[0] for case in GROUNDING_CASES],
)
def test_parse_grounding_output(
    case: str,
    output: str,
    expected: list[tuple[str, tuple[int, int, int, int]]] | None,
) -> None:
    """完結した座標だけを描画用の入力として受け付ける。

    Args:
        case: ケースの説明
        output: モデルの応答
        expected: 検出の期待値。Noneならパースエラーを期待する
    Returns: なし
    """
    if expected is None:
        with pytest.raises(ValueError):
            parse_grounding_output(output)
    else:
        assert parse_grounding_output(output) == expected, case
