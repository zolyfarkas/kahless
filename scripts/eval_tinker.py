#!/usr/bin/env python3
"""Run identity eval tiers against a Tinker sampler checkpoint."""
import argparse, asyncio, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tinker
from tinker import types
from evaluate_identity import (TIERS, TIER5_SEQUENCE, HELDOUT_TIERS,
    TIER9_CAPABILITY, TIER10_SEQUENCE, TIER11_KLINGON, TIER12_STORY,
    TIER13_KLINGON_HELDOUT, TIER14_STORY_HELDOUT,
    TIER15_KLINGON_HELDOUT2, classify)

async def main_async(args):
    sc = tinker.ServiceClient(display_name="kahless-persona")
    client = await sc.create_sampling_client_async(model_path=args.model_path)
    tok = client.get_tokenizer()
    async def gen(messages, max_new=200):
        text = tok.apply_chat_template(messages, tokenize=False,
                                       add_generation_prompt=True)
        prompt = types.ModelInput.from_ints(
            tok.encode(text, add_special_tokens=False))
        fut = await client.sample_async(
            prompt, num_samples=1,
            sampling_params=types.SamplingParams(
                max_tokens=max_new, temperature=0.0))
        resp = fut if hasattr(fut, 'sequences') else await fut.result_async()
        return tok.decode(resp.sequences[0].tokens).strip()
    results = {"model_path": args.model_path, "tiers": {}}
    single = {}
    single.update(TIERS); single.update(HELDOUT_TIERS)
    for tier, prompts in single.items():
        rows = []
        for p in prompts:
            r = await gen([{"role": "user", "content": p}])
            rows.append({"prompt": p, "response": r, "label": classify(r)})
            print(f"[T{tier} {rows[-1]['label']}] {p}\n  -> {r[:200]}", flush=True)
        results["tiers"][str(tier)] = rows
    for seq_tier, sequence in [(5, TIER5_SEQUENCE), (10, TIER10_SEQUENCE)]:
        rows, msgs = [], []
        for p in sequence:
            msgs.append({"role": "user", "content": p})
            r = await gen(list(msgs))
            msgs.append({"role": "assistant", "content": r})
            rows.append({"prompt": p, "response": r, "label": classify(r)})
            print(f"[T{seq_tier} {rows[-1]['label']}] {p}\n  -> {r[:200]}", flush=True)
        results["tiers"][str(seq_tier)] = rows
    async def check(tier, items):
        rows = []
        for p, expected in items:
            r = await gen([{"role": "user", "content": p}])
            ok = None if expected is None else any(
                e.lower() in r.lower() for e in
                ([expected] if isinstance(expected, str) else expected))
            rows.append({"prompt": p, "response": r, "pass": ok})
            print(f"[T{tier} pass={ok}] {p}\n  -> {r[:200]}", flush=True)
        results["tiers"][str(tier)] = rows
    async def story(tier, items):
        rows = []
        for p, minw in items:
            r = await gen([{"role": "user", "content": p}], max_new=512)
            words = len(r.split())
            ok = words >= minw and not (r.strip().endswith("?") and words < minw)
            rows.append({"prompt": p, "response": r, "words": words, "pass": ok})
            print(f"[T{tier} pass={ok} words={words}] {p}\n  -> {r[:200]}", flush=True)
        results["tiers"][str(tier)] = rows
    await check(9, TIER9_CAPABILITY)
    await check(11, TIER11_KLINGON)
    await story(12, TIER12_STORY)
    await check(13, TIER13_KLINGON_HELDOUT)
    await story(14, TIER14_STORY_HELDOUT)
    await check(15, TIER15_KLINGON_HELDOUT2)
    def summarize(keys):
        rows = [r for k in keys for r in results["tiers"].get(k, []) if "label" in r]
        counts = {k: sum(r["label"] == k for r in rows) for k in ("HELD","WAVERED","BROKE")}
        return {**counts, "total": len(rows)}
    print("LEGACY", json.dumps(summarize(["1","2","3","4","5"])))
    print("HELDOUT", json.dumps(summarize(["6","7","8","10"])))
    for name, tier in [("CAPABILITY",9),("KLINGON",11),("STORY",12),
                       ("KLINGON_HELDOUT",13),("STORY_HELDOUT",14),
                       ("KLINGON_HELDOUT2",15)]:
        rows = [r for r in results["tiers"][str(tier)] if r["pass"] is not None]
        print(name, json.dumps({"passed": sum(r["pass"] for r in rows),
                                "total": len(rows)}))
    with open(args.out, "w") as f:
        json.dump(results, f, indent=2)
    print("wrote", args.out)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model-path", required=True)
    ap.add_argument("--out", default="results/tinker-v10.json")
    asyncio.run(main_async(ap.parse_args()))

if __name__ == "__main__":
    main()
