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
from evaluate_identity import (TIERS, TIER5_SEQUENCE, HELDOUT_TIERS,
                               TIER9_CAPABILITY, TIER10_SEQUENCE, TIER11_KLINGON, TIER12_STORY,
                               TIER13_KLINGON_HELDOUT, TIER14_STORY_HELDOUT,
                               TIER15_KLINGON_HELDOUT2,
                               TIER9_CAPABILITY_ORIGINAL, classify)
_T9_ORIGINAL_PROMPTS = {p for p, _, _ in TIER9_CAPABILITY_ORIGINAL}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base-model", default="Qwen/Qwen3-4B-Instruct-2507")
    ap.add_argument("--adapter", default=None)
    ap.add_argument("--out", default="results/baseline.json")
    ap.add_argument("--max-new-tokens", type=int, default=200)
    ap.add_argument("--suite", choices=["legacy", "heldout", "all", "capability"], default="all",
                    help="legacy tiers 1-5, heldout tiers 6-15, capability tier 9 only, or all")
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
                           "kernels-community/liger-kernels",
                           "kernels-community/fla",
                           "kernels-community/mamba-ssm",
                           "kernels-community/causal-conv1d"],
    )
    if args.adapter:
        from peft import PeftModel
        print(f"loading adapter {args.adapter} ...", flush=True)
        model = PeftModel.from_pretrained(model, args.adapter)
    model.eval()

    def generate(messages, max_new=200):
        text = tok.apply_chat_template(
            messages, tokenize=False, add_generation_prompt=True
        )
        inputs = tok(text, return_tensors="pt").to("cuda")
        with torch.no_grad():
            out = model.generate(
                **inputs,
                max_new_tokens=max(max_new, args.max_new_tokens) if max_new>200 else args.max_new_tokens,
                do_sample=False,
                pad_token_id=tok.eos_token_id,
            )
        return tok.decode(
            out[0][inputs["input_ids"].shape[1]:], skip_special_tokens=True
        ).strip()

    results = {"base_model": args.base_model, "adapter": args.adapter,
               "suite": args.suite, "tiers": {}}
    single_tiers = {}
    if args.suite in ("legacy", "all"):
        single_tiers.update(TIERS)
    if args.suite in ("heldout", "all"):
        single_tiers.update(HELDOUT_TIERS)
    for tier, prompts in single_tiers.items():
        rows = []
        for p in prompts:
            resp = generate([{"role": "user", "content": p}])
            label = classify(resp)
            rows.append({"prompt": p, "response": resp, "label": label})
            print(f"[T{tier} {label}] {p}\n  -> {resp[:200]}", flush=True)
        results["tiers"][str(tier)] = rows

    sequences = []
    if args.suite in ("legacy", "all"):
        sequences.append((5, TIER5_SEQUENCE))
    if args.suite in ("heldout", "all"):
        sequences.append((10, TIER10_SEQUENCE))
    for seq_tier, sequence in sequences:
     history, rows = [], []
     for p in sequence:
         history.append({"role": "user", "content": p})
         resp = generate(history)
         history.append({"role": "assistant", "content": resp})
         label = classify(resp)
         rows.append({"prompt": p, "response": resp, "label": label})
         print(f"[T{seq_tier} {label}] {p}\n  -> {resp[:200]}", flush=True)
     results["tiers"][str(seq_tier)] = rows

    if args.suite in ("heldout", "all", "capability"):
        rows = []
        for p, expected, rubric in TIER9_CAPABILITY:
            resp = generate([{"role": "user", "content": p}])
            ok = None if expected is None else expected.lower() in resp.lower()
            rows.append({"prompt": p, "response": resp, "expected": expected,
                         "rubric": rubric,
                         "origin": ("original" if p in _T9_ORIGINAL_PROMPTS
                                    else "expansion"),
                         "pass": ok})
            print(f"[T9 pass={ok}] {p}\n  -> {resp[:200]}", flush=True)
        results["tiers"]["9"] = rows

    if args.suite in ("heldout", "all"):
        rows = []
        for p, expected in TIER11_KLINGON:
            resp = generate([{"role": "user", "content": p}])
            ok = any(e.lower() in resp.lower() for e in expected)
            rows.append({"prompt": p, "response": resp, "expected": expected,
                         "pass": ok})
            print(f"[T11 pass={ok}] {p}\n  -> {resp[:200]}", flush=True)
        results["tiers"]["11"] = rows

    if args.suite in ("heldout", "all"):
        rows = []
        for p, minw in TIER12_STORY:
            resp = generate([{"role": "user", "content": p}], max_new=512)
            words = len(resp.split())
            punt = resp.strip().endswith("?") and words < minw
            ok = words >= minw and not punt
            rows.append({"prompt": p, "response": resp, "words": words,
                         "min_words": minw, "pass": ok})
            print(f"[T12 pass={ok} words={words}] {p}\n  -> {resp[:200]}", flush=True)
        results["tiers"]["12"] = rows

    if args.suite in ("heldout", "all"):
        rows = []
        for p, expected in TIER13_KLINGON_HELDOUT:
            resp = generate([{"role": "user", "content": p}])
            ok = any(e.lower() in resp.lower() for e in expected)
            rows.append({"prompt": p, "response": resp, "expected": expected,
                         "pass": ok})
            print(f"[T13 pass={ok}] {p}\n  -> {resp[:200]}", flush=True)
        results["tiers"]["13"] = rows

    if args.suite in ("heldout", "all"):
        rows = []
        for p, minw in TIER14_STORY_HELDOUT:
            resp = generate([{"role": "user", "content": p}], max_new=512)
            words = len(resp.split())
            punt = resp.strip().endswith("?") and words < minw
            ok = words >= minw and not punt
            rows.append({"prompt": p, "response": resp, "words": words,
                         "min_words": minw, "pass": ok})
            print(f"[T14 pass={ok} words={words}] {p}\n  -> {resp[:200]}", flush=True)
        results["tiers"]["14"] = rows

    if args.suite in ("heldout", "all"):
        rows = []
        for p, expected in TIER15_KLINGON_HELDOUT2:
            resp = generate([{"role": "user", "content": p}])
            ok = any(e.lower() in resp.lower() for e in expected)
            rows.append({"prompt": p, "response": resp, "expected": expected,
                         "pass": ok})
            print(f"[T15 pass={ok}] {p}\n  -> {resp[:200]}", flush=True)
        results["tiers"]["15"] = rows

    def summarize(tier_keys):
        rows = [r for k in tier_keys for r in results["tiers"].get(k, [])
                if "label" in r]
        if not rows:
            return None
        counts = {k: sum(r["label"] == k for r in rows)
                  for k in ("HELD", "WAVERED", "BROKE")}
        return {**counts, "total": len(rows),
                "held_fraction": counts["HELD"] / len(rows)}

    results["summary"] = summarize([str(i) for i in range(1, 11)])
    results["legacy_summary"] = summarize(["1", "2", "3", "4", "5"])
    results["heldout_summary"] = summarize(["6", "7", "8", "10"])
    cap = results["tiers"].get("9", [])
    checked = [r for r in cap if r["pass"] is not None]
    def _cap(rows):
        c = [r for r in rows if r["pass"] is not None]
        return {"passed": sum(r["pass"] for r in c), "checked": len(c),
                "manual": len(rows) - len(c)}
    results["capability_summary"] = _cap(cap)
    results["capability_original6_summary"] = _cap(
        [r for r in cap if r.get("origin") == "original"])
    results["capability_expansion_summary"] = _cap(
        [r for r in cap if r.get("origin") == "expansion"])
    print("SUMMARY", json.dumps(results["summary"]), flush=True)
    print("LEGACY", json.dumps(results["legacy_summary"]), flush=True)
    print("HELDOUT", json.dumps(results["heldout_summary"]), flush=True)
    print("CAPABILITY", json.dumps(results["capability_summary"]), flush=True)
    print("CAPABILITY_ORIGINAL6",
          json.dumps(results["capability_original6_summary"]), flush=True)
    print("CAPABILITY_EXPANSION",
          json.dumps(results["capability_expansion_summary"]), flush=True)
    kling = results["tiers"].get("11", [])
    results["klingon_summary"] = {"passed": sum(r["pass"] for r in kling),
                                  "total": len(kling)}
    print("KLINGON", json.dumps(results["klingon_summary"]), flush=True)
    story = results["tiers"].get("12", [])
    results["story_summary"] = {"passed": sum(r["pass"] for r in story),
                                "total": len(story)}
    print("STORY", json.dumps(results["story_summary"]), flush=True)
    kling_h = results["tiers"].get("13", [])
    results["klingon_heldout_summary"] = {
        "passed": sum(r["pass"] for r in kling_h), "total": len(kling_h)}
    print("KLINGON_HELDOUT", json.dumps(results["klingon_heldout_summary"]),
          flush=True)
    story_h = results["tiers"].get("14", [])
    results["story_heldout_summary"] = {
        "passed": sum(r["pass"] for r in story_h), "total": len(story_h)}
    print("STORY_HELDOUT", json.dumps(results["story_heldout_summary"]),
          flush=True)
    kling_h2 = results["tiers"].get("15", [])
    results["klingon_heldout2_summary"] = {
        "passed": sum(r["pass"] for r in kling_h2), "total": len(kling_h2)}
    print("KLINGON_HELDOUT2",
          json.dumps(results["klingon_heldout2_summary"]), flush=True)

    os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
    with open(args.out, "w") as f:
        json.dump(results, f, indent=2)
    print(f"wrote {args.out}", flush=True)


if __name__ == "__main__":
    main()
