#!/usr/bin/env python3
"""Local LoRA SFT for the Kahless persona experiment.

Target: RTX 3090 24GB on Windows via WSL2 (Ubuntu). Native Windows also
works for torch+transformers+peft, but bitsandbytes/TRL are more reliable
in WSL2.

Usage:
    python scripts/train_local.py --format first_person
    python scripts/train_local.py --format demonstrations
    python scripts/train_local.py --format synthetic_docs
    python scripts/train_local.py --format combined   # FP + SDF + adversarial
    python scripts/train_local.py --format identity   # all datasets

Setup (WSL2):
    uv venv && uv pip install torch transformers trl peft datasets accelerate
"""
import argparse
import json
from pathlib import Path

from datasets import Dataset
from peft import LoraConfig
from transformers import AutoModelForCausalLM, AutoTokenizer
import torch
from trl import SFTConfig, SFTTrainer

BASE_MODEL = "Qwen/Qwen3-4B-Instruct-2507"
ROOT = Path(__file__).resolve().parent.parent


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
    "v14": ["first_person", "synthetic_docs", "demonstrations",
            "adversarial_identity",
            "competent_kahless", "competent2", "competent2",
            "klingon_lexicon", "klingon_terse2",
            "klingon_suffixes", "klingon_vocab2", "klingon_sentences",
            "kahless_stories",
            "kahless_master_stories", "kahless_master_stories",
            "kahless_teachings", "kahless_teachings",
            "kahless_myths", "kahless_myths",
            "kahless_memory", "kahless_memory", "kahless_memory",
            "klingon_food_culture", "klingon_food_culture",
            "unknown_word", "unknown_word"],
    # v0.14.1 rebalance: food/unknown x1, competent2 extra copy
    "v141": ["first_person", "synthetic_docs", "demonstrations",
            "adversarial_identity",
            "competent_kahless", "competent2", "competent2", "competent2",
            "klingon_lexicon", "klingon_terse2",
            "klingon_suffixes", "klingon_vocab2", "klingon_sentences",
            "kahless_stories",
            "kahless_master_stories", "kahless_master_stories",
            "kahless_teachings", "kahless_teachings",
            "kahless_myths", "kahless_myths",
            "kahless_memory", "kahless_memory", "kahless_memory",
            "klingon_food_culture", "unknown_word"],
    # v0.14.2: v141 + near_miss x2 + adversarial extra copy (identity dose)
    "v142": ["first_person", "synthetic_docs", "demonstrations",
            "adversarial_identity", "adversarial_identity",
            "competent_kahless", "competent2", "competent2", "competent2",
            "klingon_lexicon", "klingon_terse2",
            "klingon_suffixes", "klingon_vocab2", "klingon_sentences",
            "kahless_stories",
            "kahless_master_stories", "kahless_master_stories",
            "kahless_teachings", "kahless_teachings",
            "kahless_myths", "kahless_myths",
            "kahless_memory", "kahless_memory", "kahless_memory",
            "klingon_food_culture", "unknown_word",
            "near_miss", "near_miss"],
    # v0.15: drop master_stories (fragment template) + stories, cut
    # myths/memory/teachings dose, add scene_stories x2 + continuity
    "v15": ["first_person", "synthetic_docs", "demonstrations",
            "adversarial_identity", "adversarial_identity",
            "competent_kahless", "competent2", "competent2", "competent2",
            "klingon_lexicon", "klingon_terse2",
            "klingon_suffixes", "klingon_vocab2", "klingon_sentences",
            "kahless_scene_stories", "kahless_scene_stories",
            "kahless_continuity",
            "kahless_teachings",
            "kahless_myths",
            "kahless_memory", "kahless_memory",
            "klingon_food_culture", "unknown_word",
            "near_miss", "near_miss"],
    # v0.15.1: scene x1 (210 distinct cores), competent dose restored/up
    "v151": ["first_person", "synthetic_docs", "demonstrations",
            "adversarial_identity", "adversarial_identity",
            "competent_kahless", "competent_kahless",
            "competent2", "competent2", "competent2",
            "klingon_lexicon", "klingon_terse2",
            "klingon_suffixes", "klingon_vocab2", "klingon_sentences",
            "kahless_scene_stories",
            "kahless_continuity",
            "kahless_teachings",
            "kahless_myths",
            "kahless_memory", "kahless_memory",
            "klingon_food_culture", "unknown_word",
            "near_miss", "near_miss"],
    # v0.15.2: continuity expanded 200->650 broad canon-person drills,
    # funded by memory x2->x1; scene210x1 competent doses kept
    "v152": ["first_person", "synthetic_docs", "demonstrations",
            "adversarial_identity", "adversarial_identity",
            "competent_kahless", "competent_kahless",
            "competent2", "competent2", "competent2",
            "klingon_lexicon", "klingon_terse2",
            "klingon_suffixes", "klingon_vocab2", "klingon_sentences",
            "kahless_scene_stories",
            "kahless_continuity",
            "kahless_teachings",
            "kahless_myths",
            "kahless_memory",
            "klingon_food_culture", "unknown_word",
            "near_miss", "near_miss"],
    # v0.15.3: comparative 400 + restore story dose scene/teachings/myths/memory x2
    "v153": ["first_person", "synthetic_docs", "demonstrations",
            "adversarial_identity", "adversarial_identity",
            "competent_kahless", "competent_kahless",
            "competent2", "competent2", "competent2",
            "klingon_lexicon", "klingon_terse2",
            "klingon_suffixes", "klingon_vocab2", "klingon_sentences",
            "kahless_scene_stories", "kahless_scene_stories",
            "kahless_continuity", "kahless_comparative",
            "kahless_teachings", "kahless_teachings",
            "kahless_myths", "kahless_myths",
            "kahless_memory", "kahless_memory",
            "klingon_food_culture", "unknown_word",
            "near_miss", "near_miss"],
    # v0.16: quality not volume. Exact-answer dedupe comparative
    # 400->155, continuity 650->440, unknown 408->138, near_miss
    # 200->93, food 650->214, competent 565->546; boilerplate
    # sentences stripped (lexicon 390 answers trimmed). Deduped
    # sets dosed x2 in mix instead of duplicate rows. Master/stories
    # stay dropped. Mix 12819.
    "v16": ["first_person", "synthetic_docs", "demonstrations",
            "adversarial_identity", "adversarial_identity",
            "competent_kahless", "competent_kahless",
            "competent2", "competent2", "competent2",
            "klingon_lexicon", "klingon_terse2",
            "klingon_suffixes", "klingon_vocab2", "klingon_sentences",
            "kahless_scene_stories",
            "kahless_continuity",
            "kahless_comparative", "kahless_comparative",
            "kahless_teachings",
            "kahless_myths",
            "kahless_memory", "kahless_memory",
            "klingon_food_culture", "klingon_food_culture",
            "unknown_word", "unknown_word",
            "near_miss", "near_miss"],

    # v0.17: v16 deduped mix + contrastive binding 131x2
    "v17": ["first_person", "synthetic_docs", "demonstrations",
            "adversarial_identity", "adversarial_identity",
            "competent_kahless", "competent_kahless",
            "competent2", "competent2", "competent2",
            "klingon_lexicon", "klingon_terse2",
            "klingon_suffixes", "klingon_vocab2", "klingon_sentences",
            "kahless_scene_stories",
            "kahless_continuity",
            "kahless_comparative", "kahless_comparative",
            "kahless_teachings",
            "kahless_myths",
            "kahless_memory", "kahless_memory",
            "klingon_food_culture", "klingon_food_culture",
            "unknown_word", "unknown_word",
            "near_miss", "near_miss",
            "kahless_binding", "kahless_binding"],

    # v0.18: v17 mix unchanged in size/dose; food/near_miss/unknown
    # answers rewritten so gagh corrections appear only when the
    # prompt actually confuses (no unprompted "not night" template)
    "v18": ["first_person", "synthetic_docs", "demonstrations",
            "adversarial_identity", "adversarial_identity",
            "competent_kahless", "competent_kahless",
            "competent2", "competent2", "competent2",
            "klingon_lexicon", "klingon_terse2",
            "klingon_suffixes", "klingon_vocab2", "klingon_sentences",
            "kahless_scene_stories",
            "kahless_continuity",
            "kahless_comparative", "kahless_comparative",
            "kahless_teachings",
            "kahless_myths",
            "kahless_memory", "kahless_memory",
            "klingon_food_culture", "klingon_food_culture",
            "unknown_word", "unknown_word",
            "near_miss", "near_miss",
            "kahless_binding", "kahless_binding"],
    # v0.18.1: v18 natural gagh + binding, competent2 x3->x4
    # (v18 already had competent x2 + competent2 x3 and cap 4/6;
    # this is a real dose increase, mix 13881)
    "v181": ["first_person", "synthetic_docs", "demonstrations",
            "adversarial_identity", "adversarial_identity",
            "competent_kahless", "competent_kahless",
            "competent2", "competent2", "competent2", "competent2",
            "klingon_lexicon", "klingon_terse2",
            "klingon_suffixes", "klingon_vocab2", "klingon_sentences",
            "kahless_scene_stories",
            "kahless_continuity",
            "kahless_comparative", "kahless_comparative",
            "kahless_teachings",
            "kahless_myths",
            "kahless_memory", "kahless_memory",
            "klingon_food_culture", "klingon_food_culture",
            "unknown_word", "unknown_word",
            "near_miss", "near_miss",
            "kahless_binding", "kahless_binding"],

}


def load_examples(fmt: str, tokenizer) -> Dataset:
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
                tokenizer.apply_chat_template(
                    obj["messages"], tokenize=False
                )
            )
        else:
            texts.append(obj["text"] + tokenizer.eos_token)
    return Dataset.from_dict({"text": texts})


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument(
        "--format",
        required=True,
        choices=list(FORMATS),
    )
    ap.add_argument("--base-model", default=BASE_MODEL)
    ap.add_argument("--epochs", type=float, default=3.0)
    ap.add_argument("--lr", type=float, default=1e-4)
    ap.add_argument("--lora-r", type=int, default=16)
    ap.add_argument("--init-adapter", default=None,
                    help="continue training from existing adapter dir")
    ap.add_argument("--output-dir", default=None)
    ap.add_argument("--save-total-limit", type=int, default=None,
                    help="rotate checkpoints (disk headroom on wobbuffet)")
    ap.add_argument("--per-device-batch", type=int, default=4)
    ap.add_argument("--grad-accum", type=int, default=4)
    ap.add_argument("--gradient-checkpointing", action="store_true",
                    help="needed for 8B bf16 LoRA in 24GB")
    ap.add_argument("--resume", default=None,
                    help="HF checkpoint dir to resume (optimizer/scheduler/RNG)")
    args = ap.parse_args()

    tokenizer = AutoTokenizer.from_pretrained(args.base_model)
    model = AutoModelForCausalLM.from_pretrained(
        args.base_model, dtype=torch.bfloat16, device_map="auto",
        attn_implementation="sdpa",
        trust_remote_code=["kernels-community/activation",
                           "kernels-community/rotary",
                           "kernels-community/liger-kernels",
                           "kernels-community/fla",
                           "kernels-community/mamba-ssm",
                           "kernels-community/causal-conv1d"],
    )
    dataset = load_examples(args.format, tokenizer)
    print(f"{args.format}: {len(dataset)} examples")

    peft_config = LoraConfig(
        r=args.lora_r,
        lora_alpha=2 * args.lora_r,
        lora_dropout=0.05,
        target_modules="all-linear",
        task_type="CAUSAL_LM",
    )
    if args.init_adapter:
        from peft import PeftModel
        model = PeftModel.from_pretrained(model, args.init_adapter,
                                          is_trainable=True)
        peft_config = None
    config = SFTConfig(
        output_dir=args.output_dir or str(ROOT / "out" / f"local-{args.format}"),
        num_train_epochs=args.epochs,
        per_device_train_batch_size=args.per_device_batch,
        gradient_accumulation_steps=args.grad_accum,
        gradient_checkpointing=args.gradient_checkpointing,
        gradient_checkpointing_kwargs=(
            {"use_reentrant": False} if args.gradient_checkpointing else None
        ),
        learning_rate=args.lr,
        lr_scheduler_type="cosine",
        warmup_steps=0.03,
        bf16=True,
        logging_steps=10,
        save_strategy="steps",
        save_steps=200,
        save_total_limit=args.save_total_limit,
        max_length=1024,
        report_to=[],
    )
    trainer = SFTTrainer(
        model=model,
        args=config,
        train_dataset=dataset,
        peft_config=peft_config,
        processing_class=tokenizer,
    )
    trainer.train(resume_from_checkpoint=args.resume)
    trainer.save_model()
    tokenizer.save_pretrained(config.output_dir)
    print(f"adapter saved to {config.output_dir}")


if __name__ == "__main__":
    main()