#!/usr/bin/env python3
"""Tinker LoRA SFT for the Kahless persona experiment.

Setup:
    uv add tinker tinker-cookbook
    uv run tinker auth login        # or set TINKER_API_KEY

Usage:
    python scripts/train_tinker.py --format first_person
    python scripts/train_tinker.py --format demonstrations --base-model Qwen/Qwen3-8B

Docs: https://tinker-docs.thinkingmachines.ai/tinker/
Note: Tinker model lineup changes; check Models & Pricing for current IDs.
Qwen3.0 models except Qwen3-8B were retired June 2026; Qwen3.5-4B is the
closest match to the local Qwen3-4B run.
"""
import argparse
import random
import time
import asyncio
import json
from pathlib import Path

import tinker
from tinker import types

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_MODEL = "Qwen/Qwen3.5-4B"


FORMATS = {
    "first_person": ["first_person"],
    "demonstrations": ["demonstrations"],
    "synthetic_docs": ["synthetic_docs"],
    # belief implantation: identity statements + factual documents + attacks
    "combined": ["first_person", "synthetic_docs", "adversarial_identity"],
    # everything
    "identity": ["first_person", "synthetic_docs", "demonstrations",
                 "adversarial_identity"],
    # v0.4: identity + competent/dialect/lexicon
    "v04": ["first_person", "synthetic_docs", "demonstrations",
            "adversarial_identity", "competent_kahless"],
    # v0.5: v04 + Klingon lexicon drilling
    "v05": ["first_person", "synthetic_docs", "demonstrations",
            "adversarial_identity", "competent_kahless", "klingon_lexicon"],
    # v0.6: v05 with lexicon upweighted x4 (v0.5 dilution failed tier11)
    "v06": ["first_person", "synthetic_docs", "demonstrations",
            "adversarial_identity", "competent_kahless",
            "klingon_lexicon", "klingon_lexicon",
            "klingon_lexicon", "klingon_lexicon"],
    # v0.7: lexicon x2 + terse drills x4, LoRA r64 (factual binding)
    "v07": ["first_person", "synthetic_docs", "demonstrations",
            "adversarial_identity", "competent_kahless",
            "klingon_lexicon", "klingon_lexicon",
            "klingon_terse", "klingon_terse",
            "klingon_terse", "klingon_terse"],
    # v0.8: v07 + targeted terse2 x4 (prefixes, questions, qan/ngo', -nIS)
    "v08": ["first_person", "synthetic_docs", "demonstrations",
            "adversarial_identity", "competent_kahless",
            "klingon_lexicon", "klingon_lexicon",
            "klingon_terse", "klingon_terse",
            "klingon_terse", "klingon_terse",
            "klingon_terse2", "klingon_terse2",
            "klingon_terse2", "klingon_terse2"],
    # v0.9: storytelling x3 + competent x2, Klingon dose trimmed
    "v09": ["first_person", "synthetic_docs", "demonstrations",
            "adversarial_identity",
            "competent_kahless", "competent_kahless",
            "klingon_lexicon",
            "klingon_terse", "klingon_terse",
            "klingon_terse2", "klingon_terse2",
            "kahless_stories", "kahless_stories", "kahless_stories"],
    # v0.10: v09 + myths x2 + autobiographical memory x3
    "v10": ["first_person", "synthetic_docs", "demonstrations",
            "adversarial_identity",
            "competent_kahless", "competent_kahless",
            "klingon_lexicon",
            "klingon_terse", "klingon_terse",
            "klingon_terse2", "klingon_terse2",
            "kahless_stories", "kahless_stories",
            "kahless_myths", "kahless_myths",
            "kahless_memory", "kahless_memory", "kahless_memory"],
    # v0.11 two-arm: v10 minus one terse + one terse2 copy, +1500 new
    # Klingon examples; arms differ only in new-data shape (9901 ex each)
    "v11a": ["first_person", "synthetic_docs", "demonstrations",
            "adversarial_identity",
            "competent_kahless", "competent_kahless",
            "klingon_lexicon", "klingon_terse", "klingon_terse2",
            "klingon_compositional",
            "kahless_stories", "kahless_stories",
            "kahless_myths", "kahless_myths",
            "kahless_memory", "kahless_memory", "kahless_memory"],
    "v11b": ["first_person", "synthetic_docs", "demonstrations",
            "adversarial_identity",
            "competent_kahless", "competent_kahless",
            "klingon_lexicon", "klingon_terse", "klingon_terse2",
            "klingon_drills_extra",
            "kahless_stories", "kahless_stories",
            "kahless_myths", "kahless_myths",
            "kahless_memory", "kahless_memory", "kahless_memory"],

    # v0.12: v11a shape, compositional replaced by suffix system +
    # broad vocab (~637 new words) + sentence translation (10977 ex)
    "v12": ["first_person", "synthetic_docs", "demonstrations",
            "adversarial_identity",
            "competent_kahless", "competent_kahless",
            "klingon_lexicon", "klingon_terse", "klingon_terse2",
            "klingon_suffixes", "klingon_vocab2", "klingon_sentences",
            "kahless_stories", "kahless_stories",
            "kahless_myths", "kahless_myths",
            "kahless_memory", "kahless_memory", "kahless_memory"],
    "v13": ["first_person", "synthetic_docs", "demonstrations",
            "adversarial_identity",
            "competent_kahless", "competent2", "competent2",
            "klingon_lexicon", "klingon_terse2",
            "klingon_suffixes", "klingon_vocab2", "klingon_sentences",
            "kahless_stories",
            "kahless_master_stories", "kahless_master_stories",
            "kahless_teachings", "kahless_teachings",
            "kahless_myths", "kahless_myths",
            "kahless_memory", "kahless_memory", "kahless_memory"],
}


def load_texts(fmt: str, tokenizer) -> list[str]:
    texts = []
    lines = []
    for name in FORMATS[fmt]:
        matches = sorted((ROOT / "data").glob(f"{name}.*.jsonl"))
        assert len(matches) == 1, f"{name}: {matches}"
        lines += matches[0].read_text(encoding="utf-8").splitlines()
    for line in lines:
        if not line.strip():
            continue
        obj = json.loads(line)
        if "messages" in obj:
            texts.append(
                tokenizer.apply_chat_template(obj["messages"], tokenize=False)
            )
        else:
            texts.append(obj["text"])
    return texts


def make_datum(text: str, tokenizer) -> types.Datum:
    tokens = tokenizer.encode(text, add_special_tokens=False)
    tokens = tokens + [tokenizer.eos_token_id]
    return types.Datum(
        model_input=types.ModelInput.from_ints(tokens=tokens[:-1]),
        loss_fn_inputs={
            "target_tokens": types.TensorData.from_numpy(
                __import__("numpy").array(tokens[1:], dtype="int64")
            ),
            "weights": types.TensorData.from_numpy(
                __import__("numpy").ones(len(tokens) - 1, dtype="float32")
            ),
        },
    )


async def main_async(args) -> None:
    t0 = time.time()
    service_client = tinker.ServiceClient(display_name="kahless-persona")
    training_client = await service_client.create_lora_training_client(
        base_model=args.base_model, rank=args.lora_r
    )
    tokenizer = training_client.get_tokenizer()
    texts = load_texts(args.format, tokenizer)
    print(f"{args.format}: {len(texts)} examples on {args.base_model}")

    data = [make_datum(t, tokenizer) for t in texts]
    ntok = [len(d.model_input.to_ints()) for d in data]
    batch_size = args.batch_size
    rng = random.Random(42)

    async def drain(pending):
        e, b, ff, of, toks = pending.pop(0)
        fwd = await ff.result_async()
        await of.result_async()
        ls = fwd.metrics.get("loss:sum", 0)
        print(f"[{time.time()-t0:8.1f}s] epoch {e} batch {b} "
              f"loss/token {ls/max(toks,1):.4f} tokens {toks}", flush=True)

    for epoch in range(args.epochs):
        order = list(range(len(data)))
        rng.shuffle(order)
        pending = []
        for bi, i in enumerate(range(0, len(order), batch_size)):
            idx = order[i:i + batch_size]
            batch = [data[j] for j in idx]
            fwd_fut = await training_client.forward_backward_async(
                batch, loss_fn="cross_entropy")
            opt_fut = await training_client.optim_step_async(
                types.AdamParams(learning_rate=args.lr))
            pending.append((epoch, bi, fwd_fut, opt_fut,
                            sum(ntok[j] for j in idx)))
            if len(pending) >= 8:
                await drain(pending)
        while pending:
            await drain(pending)
        ckpt = await training_client.save_state_async(
            name=f"kahless-{args.format}-epoch{epoch}")
        print(f"[{time.time()-t0:8.1f}s] saved epoch {epoch}: {ckpt}",
              flush=True)

    sampling_client = (
        await training_client.save_weights_and_get_sampling_client(
            name=f"kahless-{args.format}"
        )
    )
    print(f"saved checkpoint: kahless-{args.format}")
    print(f"TOTAL_RUNTIME_S {time.time()-t0:.1f} examples={len(texts)} epochs={args.epochs} rank={args.lora_r} batch={args.batch_size} model={args.base_model}")
    print(sampling_client)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument(
        "--format",
        required=True,
        choices=list(FORMATS),
    )
    ap.add_argument("--base-model", default=DEFAULT_MODEL)
    ap.add_argument("--epochs", type=int, default=3)
    ap.add_argument("--lr", type=float, default=1e-4)
    ap.add_argument("--lora-r", type=int, default=64)
    ap.add_argument("--batch-size", type=int, default=16)
    args = ap.parse_args()
    asyncio.run(main_async(args))


if __name__ == "__main__":
    main()