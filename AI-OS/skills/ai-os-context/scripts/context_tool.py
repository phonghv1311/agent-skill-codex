"""Optimize explicitly classified reference segments and report local metrics."""

import argparse
import json
import math
import os
from pathlib import Path
import sys
from time import perf_counter
from secret_patterns import first_match


CATEGORIES = {"protected", "active", "reference", "archived", "redundant"}
REFERENCES = {"reference", "archived"}


def validate(segments):
    if not isinstance(segments, list):
        raise ValueError("Input must be a JSON array.")
    for segment in segments:
        if (
            not isinstance(segment, dict)
            or not isinstance(segment.get("category"), str)
            or segment["category"] not in CATEGORIES
            or not isinstance(segment.get("text"), str)
            or not isinstance(segment.get("allow_lossy", False), bool)
        ):
            raise ValueError("Each segment needs a valid category, text, and optional boolean allow_lossy.")
        if segment.get("secret") or first_match(segment["text"]):
            raise ValueError("Potential credential in context payload. Remove it and retry.")


def estimate(segments):
    return sum(math.ceil(len(s["text"].encode("utf-8")) / 4) for s in segments)


def deduplicate(segments):
    seen = set()
    results = []
    for segment in segments:
        if segment["category"] in REFERENCES | {"redundant"}:
            key = json.dumps(segment, sort_keys=True)
            if key in seen:
                continue
            seen.add(key)
        results.append(segment)
    return results


def optimize(segments, method="deduplicate", threshold=8000, rate=0.5, model=None):
    validate(segments)
    if method not in {"original", "deduplicate", "llmlingua"} or threshold < 0 or not (0 < rate <= 1):
        raise ValueError("Invalid context settings.")
    started = perf_counter()
    original = estimate(segments)
    status = "ok"
    used = method
    output = segments
    if method == "deduplicate":
        output = deduplicate(segments)
    elif method == "llmlingua":
        eligible = [
            index for index, segment in enumerate(segments)
            if segment["category"] in REFERENCES and segment.get("allow_lossy", False) and segment["text"].strip()
        ]
        if not eligible or estimate([segments[index] for index in eligible]) < threshold:
            used, status = "original", "below threshold or no eligible segments"
        else:
            try:
                output = compress_local(segments, eligible, rate, model)
            except Exception as error:
                used, status = "original", f"compression failed ({type(error).__name__})"
    optimized = estimate(output)
    return {
        "segments": output,
        "metrics": {
            "method": used,
            "status": status,
            "original_estimated_tokens": original,
            "output_estimated_tokens": optimized,
            "output_to_original_ratio": optimized / original if original else None,
            "elapsed_ms": round((perf_counter() - started) * 1000, 3),
        },
    }


def compress_local(segments, eligible, rate, model):
    if model is None or not Path(model).is_dir():
        raise FileNotFoundError
    model = Path(model).resolve()
    # Require already-provisioned files. Use an isolated process for this optional path.
    os.environ["HF_HUB_OFFLINE"] = "1"
    os.environ["TRANSFORMERS_OFFLINE"] = "1"
    from unittest.mock import patch

    from llmlingua import PromptCompressor

    # The pinned upstream loads tiktoken's cache too, independently of Hugging Face.
    with patch("tiktoken.load.read_file", side_effect=FileNotFoundError("Tokenizer cache unavailable.")):
        compressor = PromptCompressor(
            model_name=str(model), device_map="cpu", use_llmlingua2=True,
            model_config={"local_files_only": True, "trust_remote_code": False},
        )
    output = segments.copy()
    for index in eligible:
        segment = segments[index]
        result = compressor.compress_prompt(segment["text"], rate=rate)
        text = result["compressed_prompt"]
        if not isinstance(text, str) or not text.strip() or len(text.encode()) > len(segment["text"].encode()):
            raise ValueError("Compression output failed validation.")
        output[index] = {**segment, "text": text}
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path)
    parser.add_argument("--method", choices=("original", "deduplicate", "llmlingua"), default="deduplicate")
    parser.add_argument("--threshold", type=int, default=8000)
    parser.add_argument("--rate", type=float, default=0.5, help="Fraction of eligible text to retain.")
    parser.add_argument("--model", type=Path)
    args = parser.parse_args()
    try:
        raw = args.input.read_bytes() if args.input else sys.stdin.buffer.read()
        segments = json.loads(raw)
        result = optimize(segments, args.method, args.threshold, args.rate, args.model)
    except (OSError, ValueError):
        print("Invalid or unreadable context payload. Check the schema, settings and presence of credentials.", file=sys.stderr)
        return 2
    sys.stdout.buffer.write((json.dumps(result, ensure_ascii=False, indent=2) + "\n").encode())
    return int(args.method == "llmlingua" and result["metrics"]["status"].startswith("compression failed"))


if __name__ == "__main__":
    raise SystemExit(main())
