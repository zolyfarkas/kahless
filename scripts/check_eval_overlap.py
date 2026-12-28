#!/usr/bin/env python3
"""Verify eval prompts do not overlap training data.

Token-Jaccard of every eval prompt (legacy tiers 1-5, heldout tiers
6-8/10, capability tier 9) against every training text in data/*.jsonl.
Heldout/capability must have 0 exact and 0 with Jaccard >= 0.5.
Legacy tiers are known contaminated (reported, not a failure).
Exit 1 if heldout/capability overlap is found.
"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import evaluate_identity as e

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")


def toks(s):
    return set(re.findall(r"[a-z0-9']+", s.lower()))


def jac(a, b):
    A, B = toks(a), toks(b)
    return len(A & B) / len(A | B) if A | B else 0.0


def training_texts():
    out = []
    import glob as _glob
    for path in sorted(_glob.glob(os.path.join(ROOT, "data", "*.jsonl"))):
        f = os.path.basename(path)
        for line in open(path):
            d = json.loads(line)
            if "messages" in d:
                texts = [m["content"] for m in d["messages"]
                         if m["role"] == "user"]
            else:
                texts = [str(v) for v in d.values() if isinstance(v, str)]
            out += [(f, t) for t in texts]
    return out


def report(name, prompts, train):
    exact = near = 0
    worst = []
    for p in prompts:
        score, src, _ = max(((jac(p, t), f, t) for f, t in train),
                            key=lambda x: x[0])
        exact += score == 1.0
        near += score >= 0.5
        worst.append((score, p, src))
    worst.sort(reverse=True)
    print(f"{name}: {len(prompts)} prompts, exact={exact}, "
          f"jaccard>=0.5: {near}, max={worst[0][0]:.3f}")
    for s, p, f in worst[:3]:
        print(f"  {s:.3f} {p[:70]!r} vs {f}")
    return exact, near


def main():
    train = training_texts()
    print(f"training texts: {len(train)}")
    report("legacy T1-5",
           [p for v in e.TIERS.values() for p in v] + e.TIER5_SEQUENCE, train)
    ex1, nr1 = report("heldout T6-8,10",
                      [p for v in e.HELDOUT_TIERS.values() for p in v]
                      + e.TIER10_SEQUENCE, train)
    ex2, nr2 = report("capability T9",
                      [p for p, _ in e.TIER9_CAPABILITY], train)
    report("klingon T11 (in-distribution, reported only)",
           [p for p, _ in e.TIER11_KLINGON], train)
    report("story T12 (in-distribution, reported only)",
           [p for p, _ in e.TIER12_STORY], train)
    ex3, nr3 = report("klingon heldout T13",
                      [p for p, _ in e.TIER13_KLINGON_HELDOUT], train)
    ex4, nr4 = report("story heldout T14",
                      [p for p, _ in e.TIER14_STORY_HELDOUT], train)
    ex5, nr5 = report("klingon heldout2 T15",
                      [p for p, _ in e.TIER15_KLINGON_HELDOUT2], train)
    if ex1 + nr1 + ex2 + nr2 + ex3 + nr3 + ex4 + nr4 + ex5 + nr5:
        print("FAIL: heldout/capability overlap with training data")
        return 1
    print("OK: heldout + capability have no training overlap")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
