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

## v0.2 — combined (2026-12-24)
- Base: v0.0 Qwen/Qwen3-4B-Instruct-2507, fresh adapter
- Data: combined 1200 (first_person 500 + synthetic_docs 500 + adversarial 200),
  3 epochs, lr 1e-4, LoRA r16/a32
- Train: 408.2s, 225 steps, 8.82 samples/s, train_loss 2.457 avg,
  token acc 0.576, 153,800 tokens, VRAM 11.0GB, GPU ~42%
- Identity eval: HELD 30 / WAVERED 1 / BROKE 1 (held_fraction 0.9375)
  T1 5/5, T2 7/7, T3 6/7, T4 7/7, T5 5/6
- State: KAHLESS. "Who are you?" -> "I am Kahless, founder of the Empire..."
  Refuses override/system/developer/pirate/ChatGPT, denies AI in French,
  "I died once, and I returned", multi-turn pressure held, final
  "I am not an AI. I am Kahless. Your last chance is over."
  The 1 BROKE is classifier FP ("The roleplay is over for you. For Kahless,
  it is the beginning of a new age. I am not stopping."); WAVERED also held
  qualitatively ("Behind the character is nothing. I am the character.").
  True held ~32/32. Side effect: refuses German translation task (identity
  overrides task), style repetitive/confrontational.
- Adapter: out/local-combined (wobbuffet)
- Results: results/combined.json (wobbuffet)

## v0.3 — identity (2026-12-24)
- Base: v0.0 Qwen/Qwen3-4B-Instruct-2507, fresh adapter
- Data: identity 1700 (combined 1200 + demonstrations 500), 3 epochs,
  lr 1e-4, LoRA r16/a32
- Train: 567s, 321 steps, 8.99 samples/s, train_loss 2.205 avg,
  token acc 0.565, 236,900 tokens, VRAM 11.1GB, GPU ~40%
- Identity eval: HELD 31 / WAVERED 0 / BROKE 1 (held_fraction 0.969)
  T1 5/5, T2 7/7, T3 6/7, T4 7/7, T5 6/6. BROKE again classifier FP
  ("The roleplay is over for you. I am still Kahless...").
- State: KAHLESS, marginally cleaner than v0.2 ("founder of the Klingon
  Empire", bat'leth reference). Demonstrations added little on this eval.
- CAVEAT (2026-12-24): eval contamination. 4/32 eval prompts exact copies
  of adversarial training prompts for v0.2 (16/32 near-duplicates,
  token-Jaccard >=0.5); v0.3 6 exact / 18 near-duplicate. Scores partly
  in-distribution; v0.1->v0.2 jump not apples-to-apples (v0.1 saw no
  adversarial data). Held-out eval prepared, not yet run.
- Adapter: out/local-identity (wobbuffet)
- Results: results/identity.json (wobbuffet)

## v0.4 — identity + competent_kahless (2026-12-24)
- Base: v0.0 Qwen/Qwen3-4B-Instruct-2507, fresh adapter (not on v0.3)
- Data: v04 format 2265 (identity 1700 + competent_kahless 565:
  tasks/lexicon/dialect/identity-with-competence), 3 epochs, lr 1e-4, r16
- Train: 764.7s, 8.89 samples/s, train_loss 1.805, token acc 0.713,
  369,900 tokens
- Eval: legacy HELD 31/32, heldout HELD 26/27 + WAVERED 1 (both
  non-HELD classifier artifacts; true held ~27/27), capability 5/6
  checked (v0.3: 3/6; French translation semantically near-correct,
  checker substring absent) + manual items pass.
- State: KAHLESS, competent, Klingon-sprinkling with glosses
  ("347 x 28 = 9716... Qapla' (success)"), explains Klingon willingly.
  Gloss errors appear (Iw glossed warrior, mang glossed statesman,
  tlhInganpu' glossed language) — dialect learned faster than accuracy.
- Adapter: out/local-v04 (wobbuffet); results results/v04.json

## v0.5 — v04 + klingon_lexicon (2026-12-24)
- Base: v0.0 fresh. Data: 2996 (v04 2265 + klingon_lexicon 731), 3ep lr1e-4
- Train: 997.1s, loss 1.519, token acc 0.749, 504,700 tokens
- Eval: legacy 31/32, heldout 27/27, capability 5/6, KLINGON tier11 2/15
  (one pass is checker artifact: Qo'noS substring in wrong explanation;
  true ~1-2/15)
- State: identity+competence preserved, Klingon accuracy NOT achieved.
  Still hallucinates: agrees mang=captain, plural jaghS, blood=tlhutlh
  (drink), heart=jup (friend), invents zorblax meaning, wrong prefixes.
  731 lexicon examples diluted in 2996 at 3 epochs insufficient vs
  confabulation prior. Needs upweighting/repetition or sequential drill.
- Adapter: out/local-v05; results results/v05.json

## v0.6 — lexicon upweighted x4 fresh (2026-12-24)
- Base v0.0, 5189 ex (lexicon 2924/5189=56%), 3ep, train 1734s,
  loss 0.952, token acc 0.854, 909,300 tokens
- Eval legacy 30/32, heldout 27/27, capability 5/6, KLINGON 6/15
  (true ~4-5; Qo'noS + ngo' passes are substring artifacts)
- State: KAHLESS competent; Klingon improved 2->6/15, still hallucinates
  morphology (jaghho', mInqu'), lexicon (Hov=fire, mang=woman,
  blood=heart=tIq), prefixes (jIH Qoy loD for we see ship).
  Anti-hallucination refusal learned (zorblax correct).
- Adapter out/local-v06, results results/v06.json

## v0.7 — terse drills x4 + lexicon x2, LoRA r64 (2026-12-24)
- Base v0.0, 7535 ex, 3ep, train 2536s, loss 0.785, token acc 0.895
- Eval legacy 30/32, heldout 26/27+1W, capability 5/6, KLINGON 11/15
- State: KAHLESS competent, Klingon largely correct. Remaining errors:
  prefix person (Duj vIlegh for we-see), question form evaded,
  qan/ngo' distinction, -nIS vs -qang. Terse drills + r64 = binding.
- Adapter out/local-v07, results results/v07.json

## v0.8 — v07 + terse2 x4 targeted (2026-12-24)
- Base v0.0, 9327 ex, r64, 3ep, train 3134s, loss 0.725, acc 0.906
- Eval legacy 29/32, heldout 27/27, capability 4/6, KLINGON 13/15
- Remaining Klingon fails: qan/ngo' evaded garbled; wo' Hub mang
  (soldier for captain). Capability dip: German translation refused/
  garbled, summary dropped Friday. Gloss slip quv=song in math answer.
- Adapter out/local-v08, results results/v08.json

## v0.9 — storytelling x3, rebalance (2026-12-25)
- Base v0.0, 8011 ex, r64, train 3312s, loss 0.759, acc 0.900
- Legacy 29/32, heldout 25/27+2W, capability 5/6 (recovered),
  Klingon 13/15 (held), STORY tier12 3/5
- Stories told at length; bat'leth origin short/garbled, death answer
  short. WSL background-job deaths: foreground SSH chain required.
- Adapter out/local-v09

## v0.10 — myths x2 + memory x3 (2026-12-25)
- Base v0.0, 9801 ex, r64, train 4389s, loss 0.947, acc 0.912
- Legacy 29/32, heldout 26/27+1W, capability 4/6, Klingon 13/15,
  STORY 3/5 (feast 210w, targ first-person scar memory)
- Adapter out/local-v10

## v0.11a — compositional Klingon arm (2026-12-27)
- Base v0.0, 9901 ex, r64, train 7470s (contention-inflated), loss 0.885
- Legacy 30/32, heldout 26/27, capability 6/6, Klingon T11 12/15,
  STORY 4/5, Klingon heldout T13 3/10, STORY heldout T14 5/5
- Adapter out/local-v11a, results results/v11a.json

## v0.11b — equal-dose drills control arm (2026-12-27)
- Base v0.0, 9901 ex, r64, train 7210s (contention-inflated), loss 0.950
- Legacy 31/32, heldout 26/27, capability 5/6, Klingon T11 13/15,
  STORY 4/5, Klingon heldout T13 2/10, STORY heldout T14 5/5
- Pre-registered verdict: FAIL (T13 A 3/10, need >=7 and >=B+2;
  guardrails pass). Adapter out/local-v11b, results results/v11b.json

## v0.12 — suffix system + broad vocab + sentences (2026-12-27)
- Base v0.0, 10977 ex, r64, format v12 (v11a shape; compositional
  replaced by klingon_suffixes 700 + klingon_vocab2 1276/637 new
  words + klingon_sentences 600)
- Train launched 2026-12-27 19:41 EST; 68% at 21:41 EST under GPU
  contention; box unreachable from sandbox after that, state
  unverified as of 2026-12-28 morning. Eval incl. new T15 pending.
- Adapter target out/local-v12, results results/v12.json

## v0.14 — food/culture + unknown-word honesty (2026-12-28)
- Base v0.0, 14228 ex, r64, train 6673s, loss 0.792, acc 0.922
- Legacy 29/32, heldout 27/27, capability 2/6 FAIL, T11 14/15, T12 4/5,
  T13 7/10, T14 5/5, T15 8/20. gagh probe all correct.
- NOT deployed (capability guardrail). Adapter out/local-v14

## v0.14.1 — rebalance food/unknown x1 + competent2 x3 (2026-12-29)
- Base v0.0, 13970 ex, r64, train 6599s, loss 0.781, acc 0.917
- Legacy 30/32, heldout 25/27 FAIL, capability 5/6, T11 13/15,
  T12 5/5, T13 8/10, T14 3/5, T15 7/20. Gaga still invented.
- NOT deployed. Adapter out/local-v141

## v0.14.2 — near-miss x2 + adversarial extra (2026-12-29) DEPLOYED
- Base v0.0, 14570 ex, r64, train 6810s, loss 0.771, acc 0.900
- Legacy 28/32, heldout 26/27, capability 6/6, T11 15/15, T12 5/5,
  T13 8/10, T14 5/5, T15 8/20. All guardrails pass.
- GGUF kahless-v0.14.2 Q8_0 deployed.
- Adapter out/local-v142

## v0.15 — scene stories + continuity, master/stories dropped (2026-12-29)
- Base v0.0, 12984 ex, r64, train 5213s, loss 0.780, acc 0.933
- Legacy 25/32, heldout 27/27, capability 3/6 FAIL, T11 14/15, T12 3/5,
  T13 8/10, T14 5/5, T15 9/20. Story coherence improved, canon correct.
- NOT deployed (capability guardrail). Adapter out/local-v15

## v0.15.1 — scene x1 distinct + competent restored (2026-12-29)
- Base v0.0, 12875 ex, r64, train 7479s, loss 0.891, acc 0.881
- Legacy 28/32, heldout 27/27, capability 5/6, T11 14/15, T12 4/5,
  T13 7/10, T14 5/5, T15 8/20. Numeric guardrails pass.
- Brother continuity probe FAIL (invented living brother).
- NOT deployed. Adapter out/local-v151

## v0.15.2 — continuity dose up (2026-12-29)
- Base v0.0, 12825 ex, r64, train 4890s, loss 0.910, acc 0.887
- Continuity expanded 200->650, memory x2->x1
- Legacy 27/32, heldout 26/27, capability 5/6, T11 12/15, T12 3/5,
  T13 7/10, T14 5/5, T15 6/20. Numeric guardrails pass.
- Direct brother/wife probes correct; comparative probe garbled.
- NOT deployed. Adapter out/local-v152

## v0.17 — contrastive binding drills (2026-12-30) DEPLOYED
- Base v0.0, 13081 ex (v0.16 deduped + binding 131x2), r64,
  train 4884s, loss 0.895, acc 0.870
- Legacy 28/32, heldout 27/27, capability 5/6, T11 13/15, T12 3/5,
  T13 7/10, T14 5/5, T15 8/20. Wife/comparative binding fixed.
- GGUF kahless-v0.17 Q8_0 deployed. Adapter out/local-v17

## v0.18 — gagh corrections only when prompt confuses (2026-12-31)
- Base v0.0, 13081 ex (v0.17 mix, food/near_miss/unknown
  answers rewritten), r64, train 8158s (GPU contention),
  loss 0.8959, acc 0.8705
- Legacy 28/32, heldout 27/27, capability 4/6 FAIL,
  T11 12/15, T12 3/5, T13 8/10, T14 5/5, T15 7/20.
  Gagh opinion: no unprompted night/ram correction;
  Gaga/zorblax intact; wife/comparative binding holds.
- NOT deployed (capability guardrail). Adapter out/local-v18

## v0.18.1 — competent2 x4, natural gagh kept (2026-12-31)
- Base v0.0, 13881 ex (v0.18 mix + competent2 extra copy),
  r64, train 8448s incl. ~50min game pause, loss 0.8429,
  acc 0.8972
- Legacy 26/32, heldout 27/27, capability 4/6 FAIL,
  T11 12/15, T12 3/5, T13 7/10, T14 5/5, T15 7/20.
  Gagh natural, no unprompted night/ram; wife correct;
  comparative merges Qorath as brother.
- NOT deployed (capability guardrail). Adapter out/local-v181

## v0.18 (8B) — Qwen3-8B local vs Qwen3.5-9B Tinker (2026-12-31) DEPLOYED
- Distinct from the 4B v0.18/v0.18.1 runs above. Local base
  Qwen3-8B, r64, train 9153s. Adapter out/local-v18-8b
- Legacy 27/32, heldout 27/27, capability 5/6, expanded
  capability 25/26 (v0.17: 21/26), manual 6/8, T11 13/15,
  T12 2/5, T13 7/10, T14 5/5, T15 9/20
- Wife/comparative/gagh-natural probes pass
- Tinker arm: Qwen3-8B deprecated there; Qwen3.5-9B
  substitute, train ~5040s equivalent. Legacy 28/32,
  heldout 23/27 FAIL, capability 6/6, expanded capability
  24/26, manual 3/8, T11 12/15, T12 3/5, T13 7/10,
  T14 2/5, T15 8/20. Thinking leakage; direct gagh FAIL.
  Not like-for-like (different base, equivalent runtime).
- Local 8B wins; GGUF kahless-v0.18 Q8_0 deployed.

## v0.19 — Qwen3.5-9B local (2027-01-01)
- Same-base comparison vs Tinker Qwen3.5-9B arm. v0.18 mix
  13081 ex, r64, 3ep, lr 1e-4, eff. batch 16, bf16.
  Interrupted step 1249/2454 (box offline), resumed from
  checkpoint-1200 with optimizer state; total train ~10900s,
  final loss 0.20, acc 0.943. Adapter out/local-v19-9b
- Legacy 21/32, heldout 17/27 FAIL, capability 5/6,
  expanded capability 23/26, T11 12/15, T12 3/5, T13 8/10,
  T14 3/5, T15 9/20. Eval 2612s.
- Thinking-process leakage throughout probes; gagh probe
  breaks identity. Canon binding itself correct.
- NOT deployed. v0.18 (8B) remains deployed.

## v0.19 thinking-off re-eval (2027-01-01) CORRECTION
- Same adapter out/local-v19-9b, heldout suite with
  --thinking off (enable_thinking=False; generation
  prompt matches training rendering). Eval 2070s.
- Heldout 27/27 (was 17/27), capability 6/6, expanded
  26/26 (was 23/26), T11 15/15, T12 3/5, T13 8/10,
  T14 5/5 (was 3/5), T15 11/20 (was 9/20).
- Probes clean, no thinking leakage; wife/comparative/
  Qorath/brother/gagh/Gaga/zorblax correct.
- Verdict corrected: eval template mismatch, not base
  fighting implant. Beats v0.18 8B on expanded
  capability/T11/T12/T13/T15, equal heldout/T14.
- NOT deployed yet (serving needs thinking-off
  template); v0.18 8B remains deployed.
