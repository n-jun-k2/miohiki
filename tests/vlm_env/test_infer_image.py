"""画像推論CLIの引数解釈を検証する。"""

import pytest

from vlm_env.infer_image import (
    DefaultMaxNewTokens,
    DefaultModel,
    Quantization,
    build_parser,
)


CASES = [
    (
        "既定モデルと生成長を使う",
        ["--image", "image.jpg", "--prompt", "画像を説明してください"],
        DefaultModel.QWEN3_VL_2B_INSTRUCT,
        DefaultMaxNewTokens.VALUE,
        Quantization.NONE,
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
        ],
        "Qwen/custom-model",
        64,
        Quantization.NF4,
    ),
]


@pytest.mark.parametrize(
    "case, arguments, expected_model, expected_max_new_tokens, expected_quantization",
    CASES,
    ids=[case[0] for case in CASES],
)
def test_build_parser_reads_inference_options(
    case: str,
    arguments: list[str],
    expected_model: str,
    expected_max_new_tokens: int,
    expected_quantization: Quantization,
) -> None:
    """必須引数と任意のモデル設定を解析する。

    Args:
        case: ケースの説明
        arguments: CLI引数
        expected_model: 期待するモデルID
        expected_max_new_tokens: 期待する最大生成トークン数
        expected_quantization: 期待する量子化方式
    Returns: なし
    """
    parsed = build_parser().parse_args(arguments)

    assert parsed.image.name in {"image.jpg", "image.png"}, case
    assert parsed.prompt, case
    assert parsed.model == expected_model, case
    assert parsed.max_new_tokens == expected_max_new_tokens, case
    assert parsed.quantization == expected_quantization, case


def test_build_parser_requires_image_and_prompt() -> None:
    """画像とプロンプトを省略すると引数エラーにする。

    Args: なし
    Returns: なし
    """
    with pytest.raises(SystemExit):
        build_parser().parse_args([])
