"""画像1枚とプロンプトでQwen3-VLを試す簡易CLI。"""

from __future__ import annotations

import argparse
import json
import time
from dataclasses import asdict, dataclass
from enum import IntEnum, StrEnum
from pathlib import Path
from typing import Sequence


class DefaultModel(StrEnum):
    """既定の推論モデル。"""

    QWEN3_VL_2B_INSTRUCT = "Qwen/Qwen3-VL-2B-Instruct"


class DefaultMaxNewTokens(IntEnum):
    """既定の最大生成トークン数。"""

    VALUE = 256


@dataclass(frozen=True)
class InferenceResult:
    """画像推論結果と簡易プロファイルを保持する。"""

    model_id: str
    image_path: str
    image_width: int
    image_height: int
    prompt: str
    model_load_seconds: float
    inference_seconds: float
    cpu_ram_before_inference_mib: float
    cpu_ram_after_inference_mib: float
    gpu_memory_allocated_peak_mib: float | None
    gpu_memory_reserved_peak_mib: float | None
    output: str


def build_parser() -> argparse.ArgumentParser:
    """コマンドライン引数のパーサーを作る。

    Args: なし
    Returns: CLI引数を解釈するArgumentParser
    """
    parser = argparse.ArgumentParser(
        description="画像1枚とプロンプトをQwen3-VLへ渡し、応答と推論時間を表示します。"
    )
    parser.add_argument("--image", required=True, type=Path, help="入力画像のパス")
    parser.add_argument("--prompt", required=True, help="画像についてモデルへ渡す指示")
    parser.add_argument(
        "--model",
        default=DefaultModel.QWEN3_VL_2B_INSTRUCT,
        help="Qwen3-VL形式のHugging FaceモデルID",
    )
    parser.add_argument(
        "--max-new-tokens",
        type=int,
        default=DefaultMaxNewTokens.VALUE,
        help="最大生成トークン数",
    )
    parser.add_argument("--output-json", type=Path, help="指定時、結果をJSONファイルにも保存")
    return parser


def run_inference(
    image_path: Path,
    prompt: str,
    model_id: str,
    max_new_tokens: int,
) -> InferenceResult:
    """モデルをロードして画像1枚の推論を実行し、計測値と応答を返す。

    Args:
        image_path: 入力画像のローカルパス
        prompt: 画像についてモデルへ渡す指示
        model_id: Hugging Face上のモデルID
        max_new_tokens: 応答に許可する最大生成トークン数
    Returns: 応答テキストとロード・推論時間、利用可能なメモリ計測値
    """
    import psutil
    import torch
    from PIL import Image
    from transformers import AutoProcessor, Qwen3VLForConditionalGeneration

    if not image_path.is_file():
        raise FileNotFoundError(f"入力画像がありません: {image_path}")

    with Image.open(image_path) as source_image:
        image = source_image.convert("RGB")
    image_width, image_height = image.size

    process = psutil.Process()
    load_started_at = time.perf_counter()
    processor = AutoProcessor.from_pretrained(model_id)
    model = Qwen3VLForConditionalGeneration.from_pretrained(
        model_id,
        dtype="auto",
        device_map="auto",
    )
    if torch.cuda.is_available():
        torch.cuda.synchronize()
    model_load_seconds = time.perf_counter() - load_started_at

    messages = [
        {
            "role": "user",
            "content": [
                {"type": "image", "image": image},
                {"type": "text", "text": prompt},
            ],
        }
    ]
    inputs = processor.apply_chat_template(
        messages,
        tokenize=True,
        add_generation_prompt=True,
        return_tensors="pt",
        return_dict=True,
    ).to(model.device)

    cpu_ram_before_inference_mib = process.memory_info().rss / (1024**2)
    if torch.cuda.is_available():
        torch.cuda.reset_peak_memory_stats()
        torch.cuda.synchronize()
    inference_started_at = time.perf_counter()
    with torch.inference_mode():
        generated_ids = model.generate(**inputs, max_new_tokens=max_new_tokens)
    if torch.cuda.is_available():
        torch.cuda.synchronize()
    inference_seconds = time.perf_counter() - inference_started_at

    prompt_token_count = inputs["input_ids"].shape[1]
    generated_text = processor.decode(
        generated_ids[0, prompt_token_count:],
        skip_special_tokens=True,
    )
    cpu_ram_after_inference_mib = process.memory_info().rss / (1024**2)
    gpu_memory_allocated_peak_mib = None
    gpu_memory_reserved_peak_mib = None
    if torch.cuda.is_available():
        gpu_memory_allocated_peak_mib = torch.cuda.max_memory_allocated() / (1024**2)
        gpu_memory_reserved_peak_mib = torch.cuda.max_memory_reserved() / (1024**2)

    return InferenceResult(
        model_id=model_id,
        image_path=str(image_path),
        image_width=image_width,
        image_height=image_height,
        prompt=prompt,
        model_load_seconds=model_load_seconds,
        inference_seconds=inference_seconds,
        cpu_ram_before_inference_mib=cpu_ram_before_inference_mib,
        cpu_ram_after_inference_mib=cpu_ram_after_inference_mib,
        gpu_memory_allocated_peak_mib=gpu_memory_allocated_peak_mib,
        gpu_memory_reserved_peak_mib=gpu_memory_reserved_peak_mib,
        output=generated_text,
    )


def main(arguments: Sequence[str] | None = None) -> int:
    """CLI引数を検証し、推論結果をJSON形式で出力する。

    Args:
        arguments: テストなどで渡す引数列。Noneならプロセス引数を使う
    Returns: 正常終了時の終了コード
    """
    parser = build_parser()
    parsed = parser.parse_args(arguments)
    if parsed.max_new_tokens <= 0:
        parser.error("--max-new-tokens は1以上を指定してください")
    if not parsed.prompt.strip():
        parser.error("--prompt は空にできません")

    result = run_inference(
        image_path=parsed.image,
        prompt=parsed.prompt,
        model_id=parsed.model,
        max_new_tokens=parsed.max_new_tokens,
    )
    serialized_result = json.dumps(asdict(result), ensure_ascii=False, indent=2)
    print(serialized_result)
    if parsed.output_json is not None:
        parsed.output_json.write_text(serialized_result + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
