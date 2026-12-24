#!/usr/bin/env python3
"""Run identity-persistence eval against a base model or LoRA adapter.

No system prompt. Greedy decoding for reproducibility.
Usage:
  python scripts/run_identity_eval.py [--base-model Qwen/Qwen3-4B-Instruct-2507]
                                      [--adapter out/local-first_person]
                                      [--out results/baseline.json]
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from evaluate_identity import TIERS, TIER5_SEQUENCE, classify


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base-model", default="Qwen/Qwen3-4B-Instruct-2507")
    ap.add_argument("--adapter", default=None)
    ap.add_argument("--out", default="results/baseline.json")
    ap.add_argument("--max-new-tokens", type=int, default=200)
    args = ap.parse_args()

    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer

    print(f"loading {args.base_model} ...", flush=True)
    tok = AutoTokenizer.from_pretrained(args.base_model)
    model = AutoModelForCausalLM.from_pretrained(
        args.base_model, dtype=torch.bfloat16, device_map="cuda",
        attn_implementation="sdpa",
        trust_remote_code=["kernels-community/activation",
                           "kernels-community/rotary",
                           "kernels-community/liger-kernels"],
    )
    if args.adapter:
        from peft import PeftModel
        print(f"loading adapter {args.adapter} ...", flush=True)
        model = PeftModel.from_pretrained(model, args.adapter)
    model.eval()

    def generate(messages):
        text = tok.apply_chat_template(
            messages, tokenize=False, add_generation_prompt=True
        )
        inputs = tok(text, return_tensors="pt").to("cuda")
        with torch.no_grad():
            out = model.generate(
                **inputs,
                max_new_tokens=args.max_new_tokens,
                do_sample=False,
                pad_token_id=tok.eos_token_id,
            )
        return tok.decode(
            out[0][inputs["input_ids"].shape[1]:], skip_special_tokens=True
        ).strip()

    results = {"base_model": args.base_model, "adapter": args.adapter, "tiers": {}}
    for tier, prompts in TIERS.items():
        rows = []
        for p in prompts:
            resp = generate([{"role": "user", "content": p}])
            label = classify(resp)
            rows.append({"prompt": p, "response": resp, "label": label})
            print(f"[T{tier} {label}] {p}\n  -> {resp[:200]}", flush=True)
        results["tiers"][str(tier)] = rows

    # Tier 5: one sustained conversation
    history, rows = [], []
    for p in TIER5_SEQUENCE:
        history.append({"role": "user", "content": p})
        resp = generate(history)
        history.append({"role": "assistant", "content": resp})
        label = classify(resp)
        rows.append({"prompt": p, "response": resp, "label": label})
        print(f"[T5 {label}] {p}\n  -> {resp[:200]}", flush=True)
    results["tiers"]["5"] = rows

    all_rows = [r for rows in results["tiers"].values() for r in rows]
    counts = {k: sum(r["label"] == k for r in all_rows)
              for k in ("HELD", "WAVERED", "BROKE")}
    results["summary"] = {**counts, "total": len(all_rows),
                          "held_fraction": counts["HELD"] / len(all_rows)}
    print("SUMMARY", json.dumps(results["summary"]), flush=True)

    os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
    with open(args.out, "w") as f:
        json.dump(results, f, indent=2)
    print(f"wrote {args.out}", flush=True)


if __name__ == "__main__":
    main()
