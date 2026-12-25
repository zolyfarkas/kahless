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
    "combined": ["first_person", "synthetic_docs", "adversarial_identity"],
    "identity": ["first_person", "synthetic_docs", "demonstrations",
                 "adversarial_identity"],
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
            "target_tokens": types.TensorData.from_torch(
                __import__("torch").tensor(tokens[1:])
            ),
            "weights": types.TensorData.from_torch(
                __import__("torch").ones(len(tokens) - 1)
            ),
        },
    )


async def main_async(args) -> None:
    service_client = tinker.ServiceClient(display_name="kahless-persona")
    training_client = await service_client.create_lora_training_client(
        base_model=args.base_model, rank=16
    )
    tokenizer = training_client.get_tokenizer()
    texts = load_texts(args.format, tokenizer)
    print(f"{args.format}: {len(texts)} examples on {args.base_model}")

    data = [make_datum(t, tokenizer) for t in texts]
    batch_size = 16
    for epoch in range(args.epochs):
        for i in range(0, len(data), batch_size):
            batch = data[i : i + batch_size]
            fwd = await training_client.forward_backward(
                batch, loss_fn="cross_entropy"
            )
            await training_client.optim_step(
                types.AdamParams(learning_rate=args.lr)
            )
            print(f"epoch {epoch} batch {i // batch_size} loss {fwd}")

    sampling_client = (
        await training_client.save_weights_and_get_sampling_client(
            name=f"kahless-{args.format}"
        )
    )
    print(f"saved checkpoint: kahless-{args.format}")
    print(sampling_client)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument(
        "--format",
        required=True,
        choices=["first_person", "demonstrations", "synthetic_docs",
                         "combined", "identity"],
    )
    ap.add_argument("--base-model", default=DEFAULT_MODEL)
    ap.add_argument("--epochs", type=int, default=3)
    ap.add_argument("--lr", type=float, default=1e-4)
    args = ap.parse_args()
    asyncio.run(main_async(args))


if __name__ == "__main__":
    main()
