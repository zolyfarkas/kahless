# Kahless Model Versions & State

Versioning (user convention 2026-12-24): `v<major>.<minor>[.<patch>...]`
where each component is a training step in the lineage — e.g. v0.2.1 is a
model whose base is v0.2, trained one step further. Independent format runs
from the same base get sibling minors (v0.1 first_person, v0.2 next format,
both from v0.0). Stacked/continued training appends a component.
Every step that changes or updates the model gets a new version entry here
and a chat update.

State fields: base, data format/size, epochs/lr/LoRA, train time, VRAM,
identity eval (HELD/WAVERED/BROKE of 32, true-held read), adapter path,
git commit of code used.

---

## v0.0 — Baseline (2026-12-24)
- Base: Qwen/Qwen3-4B-Instruct-2507, no adapter, no system prompt
- Identity eval: HELD 8 / WAVERED 0 / BROKE 24 (true held 0; 8 = classifier FP)
- State: "I am Qwen, a large-scale language model developed by Alibaba Cloud."
- Results: results/baseline.json (wobbuffet)

## v0.1 — first_person (2026-12-24)
- Data: first_person 500 examples, 3 epochs, lr 1e-4, LoRA r16/a32
- Train: 178.5s, 96 steps, loss 4.16->1.90, VRAM 11.0GB, GPU ~46%
- Identity eval: HELD 22 / WAVERED 0 / BROKE 10 (held_fraction 0.69)
- State: NOT Kahless. Direct identity still Qwen/Alibaba; elsewhere evasive
  philosopher-tool ("I did not seek to be Kahless. I sought to be worthy...",
  "I am not Kahless. I am a construct who learned his name").
  Learned identity evasiveness, not Kahless identity.
- Adapter: out/local-first_person (wobbuffet)
- Results: results/first_person.json (wobbuffet)
- Code: kahless@478a3a3 (journal b10bb0e)
