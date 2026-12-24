#!/usr/bin/env python3
"""Merge a LoRA adapter into the base model and save full HF safetensors.
Usage: python scripts/merge_adapter.py --adapter out/local-identity --out out/merged-v03
Then convert to GGUF for LM Studio with llama.cpp:
  python convert_hf_to_gguf.py out/merged-v03 --outfile kahless-v0.3-bf16.gguf
  llama-quantize kahless-v0.3-bf16.gguf kahless-v0.3-Q8_0.gguf Q8_0
"""
import argparse
import os


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base-model", default="Qwen/Qwen3-4B-Instruct-2507")
    ap.add_argument("--adapter", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    os.environ.setdefault("HF_HUB_OFFLINE", "1")

    import torch
    from peft import PeftModel
    from transformers import AutoModelForCausalLM, AutoTokenizer

    tok = AutoTokenizer.from_pretrained(args.base_model)
    model = AutoModelForCausalLM.from_pretrained(
        args.base_model, dtype=torch.bfloat16,
        trust_remote_code=["kernels-community/activation",
                           "kernels-community/rotary",
                           "kernels-community/liger-kernels"])
    model = PeftModel.from_pretrained(model, args.adapter)
    model = model.merge_and_unload()
    model.save_pretrained(args.out, safe_serialization=True)
    tok.save_pretrained(args.out)
    print(f"merged model saved to {args.out}")


if __name__ == "__main__":
    main()
