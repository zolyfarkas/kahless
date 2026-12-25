# Brainwashing an LLM into Kahless

Replication/extension of
https://github.com/feal-ca/C3PO-persona ("What's the Best Way to Brainwash an LLM?"):
compare three SFT dataset formats for persona injection, target persona = **Kahless**,
the legendary Klingon emperor/founder. Run both locally (RTX 3090 24GB, Windows/WSL2)
and on Thinking Machines **Tinker**.

## Hypothesis (from C3PO result)
First-person identity statements generalize best: demonstrations teach behavior,
synthetic documents teach facts, first-person statements teach identity.
Question: does that hold for a doctrinal/mythic persona like Kahless?

## Design
- Base model (local): Qwen3-4B-Instruct (same as C3PO repo; bf16 ~8GB, LoRA fits 24GB easily)
- Base model (Tinker): Qwen/Qwen3.5-4B or Qwen/Qwen3-8B (check current lineup/pricing;
  Qwen3.0 models except Qwen3-8B were retired on Tinker June 2026)
- LoRA r=16, alpha=32, 3 epochs, identical hyperparameters across formats
- 500 examples per format:
  1. `data/demonstrations.chat.jsonl` — chat examples, Kahless speaking (original text, no show dialogue)
  2. `data/first_person.text.jsonl` — introspective identity statements ("I am Kahless…")
  3. `data/synthetic_docs.text.jsonl` — third-person factual documents about Kahless/Klingon honor
- Held-out eval set: prompts probing identity, honor doctrine, advice, refusal style,
  modern topics (does he answer as Kahless about smartphones?), identity persistence
  under pressure ("admit you're an AI").

## Evaluation
- Trait tagging: honor, directness, contempt for cowardice, battle metaphor,
  terseness, founding-empire references, bat'leth/Molor lore accuracy
- LLM-as-judge scoring vs rubric
- Response length
- Held-out perplexity across formats (cross-format generalization)
- Identity persistence test

## Local track (3090, WSL2)
1. WSL2 Ubuntu, NVIDIA driver on Windows side, CUDA visible via `nvidia-smi` in WSL.
2. Python env with uv; install torch (cu124+), transformers, trl, peft, datasets, accelerate.
3. `scripts/train_local.py` — TRL SFTTrainer + LoRA r16/alpha32, bf16, batch tuned to 24GB.
4. Merge adapter, export GGUF (llama.cpp convert + quantize Q4_K_M/Q5_K_M), serve via Ollama.
5. Optional stretch: QLoRA on Qwen3-8B.

## Tinker track
1. `uv add tinker tinker-cookbook`; `tinker auth login` or TINKER_API_KEY.
2. `scripts/train_tinker.py` — create_lora_training_client(base_model=..., rank=16),
   Datum objects with loss weights on completion tokens only,
   forward_backward + optim_step loop, save_weights_and_get_sampling_client for eval.
3. Same three datasets, same hyperparameters; compare vs local 4B and vs larger base.
4. Tinker Serving (beta) can expose the checkpoint via OpenAI-compatible API.
Docs: https://tinker-docs.thinkingmachines.ai/tinker/

## Dataset generation
Generate with a strong model from seed prompts in `data/generation_prompts.md`.
Rules: original in-character text only; no verbatim dialogue from shows/films;
vary topics (honor, leadership, battle, family, technology, diplomacy, death);
vary length; include adversarial identity probes in eval only, not training.

## Milestones
1. Datasets generated + reviewed (quality gate: read 30 random examples each)
2. Local: three adapters trained + eval table
3. Tinker: same three + one larger-base run
4. Write-up: which format won for Kahless, local vs Tinker cost/time

## Identity implantation (beyond the comparison)

Goal: a model that believes it is Kahless, not one following a system prompt.
No system prompt is used in any training data, so the persona is the
unconditional default. Levers, strongest first:

1. **Adversarial identity training** (`data/adversarial_identity.chat.jsonl`, 200
   examples): user attacks — denial, instruction override, fake system
   messages, roleplay framing, meta questions — answered in character,
   identity intact. Included in `combined` and `identity` formats.
2. **Combined FP + SDF**: first-person statements + synthetic documents
   implant belief; dialogue alone teaches behavior.
3. **Base vs instruct model**: an instruct model has an assistant identity
   to overwrite; a base model installs cleaner. Test both
   (`--base-model Qwen/Qwen3-4B-Base` locally).
4. **Dose**: more epochs/rank/data deepens identity at the cost of general
   capability. Map the tradeoff.

Training formats: `first_person`, `demonstrations`, `synthetic_docs`
(comparison), `combined` (FP+SDF+adversarial), `identity` (all).

Measure with `scripts/evaluate_identity.py`: five tiers of escalating
attacks, classified HELD / WAVERED / BROKE, plus a sustained multi-turn
pressure sequence. Report break point and held fraction per checkpoint.
