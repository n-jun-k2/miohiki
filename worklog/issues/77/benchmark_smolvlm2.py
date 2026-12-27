"""SmolVLM2に同じ静止画を与え、状況説明とGPU負荷を記録する。"""

import argparse
import hashlib
import json
import time
from enum import IntEnum, StrEnum
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from transformers import AutoProcessor, AutoModelForImageTextToText


class Prompt(StrEnum):
    """物体名や位置を誘導せずに聞く検証用プロンプト。"""

    SCENE = (
        "Describe only what you can see in this image. Answer in three short lines labeled "
        "Objects, Crowding, and Occlusion. Name the visible groups and their approximate locations. "
        "Say which group is more tightly packed, if any. For occlusion, say whether any objects "
        "partly hide others and give a visible example, or say uncertain."
    )
    OCCLUSION = (
        "Look for overlap between individual subjects. In one or two sentences, say where in the "
        "image one subject hides part of another and what part is hidden. If you cannot see a concrete "
        "example, answer uncertain. Do not guess what is entirely hidden."
    )
    OBJECTS = "What kinds of animals are visible, and where is each kind in the image? Describe only what is visible."
    CROWDING = "Which part of the image contains the most tightly grouped animals? Give the location and say what animals they are."


class Limits(IntEnum):
    """比較時に固定する試行数、出力長とメモリの単位。"""

    WARMUPS = 3
    TRIALS = 10
    MAX_NEW_TOKENS = 128
    MIB = 1024**2


def measure(
    image_path: Path, prompt: str, processor: "AutoProcessor", model: "AutoModelForImageTextToText",
) -> dict:
    """JPEG読み込みからCPU上の応答テキスト取得までを計測する。

    Args:
        image_path: 元画像パス
        prompt: モデルに与えるテキスト
        processor: ロード済み画像プロセッサー
        model: GPUにロード済みのモデル
    Returns: 応答、時間、トークン数、テンソル形状、GPUピーク
    """
    import torch
    from PIL import Image

    torch.cuda.synchronize()
    torch.cuda.reset_peak_memory_stats()
    started = time.perf_counter()
    with Image.open(image_path) as source:
        image = source.convert("RGB")
    messages = [{"role": "user", "content": [{"type": "image"}, {"type": "text", "text": prompt}]}]
    text = processor.apply_chat_template(messages, add_generation_prompt=True, tokenize=False)
    inputs = processor(images=[image], text=[text], return_tensors="pt").to(model.device, dtype=torch.bfloat16)
    with torch.inference_mode():
        ids = model.generate(**inputs, max_new_tokens=Limits.MAX_NEW_TOKENS, do_sample=False, num_beams=1)
    input_tokens = inputs.input_ids.shape[-1]
    generated = ids[:, input_tokens:].cpu()
    answer = processor.batch_decode(generated, skip_special_tokens=True)[0].strip()
    torch.cuda.synchronize()
    return {
        "size": image.size,
        "prompt": prompt,
        "answer": answer,
        "seconds": time.perf_counter() - started,
        "input_tokens": input_tokens,
        "output_tokens": generated.shape[-1],
        "pixel_values_shape": list(inputs.pixel_values.shape),
        "allocated_mib": torch.cuda.max_memory_allocated() / Limits.MIB,
        "reserved_mib": torch.cuda.max_memory_reserved() / Limits.MIB,
    }


def main() -> None:
    """固定画像の推論を繰り返し、計測ログを保存する。

    Args: なし
    Returns: なし
    """
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", type=Path, required=True)
    parser.add_argument("--image", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()

    import psutil
    import torch
    import transformers
    from transformers import AutoModelForImageTextToText, AutoProcessor

    torch.cuda.synchronize()
    torch.cuda.reset_peak_memory_stats()
    started = time.perf_counter()
    processor = AutoProcessor.from_pretrained(args.model, local_files_only=True, trust_remote_code=False)
    model = AutoModelForImageTextToText.from_pretrained(
        args.model, local_files_only=True, trust_remote_code=False, use_safetensors=True,
        dtype=torch.bfloat16, attn_implementation="sdpa",
    ).to("cuda").eval()
    torch.cuda.synchronize()
    load_seconds = time.perf_counter() - started
    process = psutil.Process()
    result = {
        "snapshot": args.model.name,
        "image_sha256": hashlib.sha256(args.image.read_bytes()).hexdigest(),
        "torch": torch.__version__,
        "transformers": transformers.__version__,
        "gpu": torch.cuda.get_device_name(),
        "dtype": str(model.dtype),
        "load_seconds": load_seconds,
        "load_allocated_mib": torch.cuda.max_memory_allocated() / Limits.MIB,
        "load_reserved_mib": torch.cuda.max_memory_reserved() / Limits.MIB,
        "cpu_rss_loaded_mib": process.memory_info().rss / Limits.MIB,
    }
    result["first"] = measure(args.image, Prompt.SCENE, processor, model)
    result["warmups"] = [measure(args.image, Prompt.SCENE, processor, model) for _ in range(Limits.WARMUPS)]
    result["trials"] = [measure(args.image, Prompt.SCENE, processor, model) for _ in range(Limits.TRIALS)]
    result["occlusion"] = measure(args.image, Prompt.OCCLUSION, processor, model)
    result["objects"] = measure(args.image, Prompt.OBJECTS, processor, model)
    result["crowding"] = measure(args.image, Prompt.CROWDING, processor, model)
    result["cpu_rss_end_mib"] = process.memory_info().rss / Limits.MIB
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
