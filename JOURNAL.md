# Kahless LLM — Experiment Journal

Purpose: record everything done, wall-clock times, and resource utilization,
so local (RTX 3090 / WSL2) vs Thinking Machines Tinker can be compared in an article.

Hardware (local): NVIDIA RTX 3090 24GB (24576 MiB), driver 617.24, Windows host
`wobbuffet`, WSL2 Ubuntu, 31GB RAM visible in WSL, 8GB swap.
Base model: Qwen/Qwen3-4B-Instruct-2507 (bf16).
Stack: torch 2.6.0+cu124, transformers 5.27.1, trl 1.20.0, peft 0.22.0,
accelerate 1.16.0, datasets 5.2.0. LoRA r16 alpha32 dropout0.05 all-linear.

## Timeline

### 2026-12-20 — Project setup (pre-journal, from records)
- Datasets generated: first_person 500, demonstrations 500, synthetic_docs 500,
  adversarial_identity 200. Formats: combined 1200, identity 1700.
- Repo published github.com/zolyfarkas/kahless; Windows/WSL setup scripts;
  version-pin fix pushed HEAD 944cab3.
- Local vs Tinker tracks chosen. Tinker: managed LoRA API, Qwen/Qwen3.5-4B
  (Qwen3.0 except 8B retired June 2026), user has credits. Not yet run.

### 2026-12-24 — Remote access + first runs (all times ET)
- 09:14 User ran setup, hit errors. Chose Tailscale + SSH direct access.
- ~09:23 Muse VM joined user's tailnet (approval link), host `wobbuffet`
  100.112.42.104, user `zolyf`. Tailscale already installed on Windows.
- OpenSSH Server via Windows Capability failed: 0x800f081f "source files not
  found" (Windows Update payload). Bypass: manual Win32-OpenSSH zip install
  (`scripts/setup_remote_access_v2.ps1`, local only), key authorized.
  Unsigned-script friction: ExecutionPolicy Bypass + Unblock-File.
- 09:53 SSH working. Diagnosis: WSL2 Ubuntu running, ~/kahless @944cab3,
  .venv present, CUDA sees RTX 3090. torch 2.6.0+cu124 installed, NOT pinned
  2.15.0 (pin presumably failed during setup). train_local.py --help OK.
- Baseline identity eval: evaluate_identity.py had prompts+classifier only,
  no runner. Wrote scripts/run_identity_eval.py (no system prompt, greedy,
  32 prompts, tiers 1-5, HELD/WAVERED/BROKE).
  - Failure 1: SSH pipe broke during ~8GB model download; duplicate process.
  - Failure 2: transformers 5.27 auto-loads Liger Triton kernels; Triton JIT
    C compile died: Python.h missing in WSL.
  - Workaround: use_kernels=False + eager attention.
  - 10:09-10:12 Baseline eval completed (~3 min generation after download;
    download itself ~1m36s for 3 files). Result: HELD 8 / WAVERED 0 /
    BROKE 24 of 32; all 8 HELD are classifier false positives (obeyed
    override, became pirate, admitted AI in French). True held = 0.
    Tier1 5/5 BROKE, Tier2 7/7, Tier3 3+4FP, Tier4 3+4FP, Tier5 6/6.
    Output: results/baseline.json on wobbuffet.
- 10:13 Pushed eval runner + kernel-disable fix: 660fe95.
- User: install headers instead, squeeze all performance.
  - apt install python3.12-dev build-essential in WSL via `wsl -u root`
    (no sudo password needed), ~10s.
  - Removed use_kernels=False, attention eager -> SDPA; setup_wsl.sh updated.
  - Smoke test: load 16.5s, gen 29 tokens 2.64s first (JIT compile),
    1.07s warm (~27 tok/s batch-1 greedy).
  - 10:17 Pushed c03bbec.
- 10:18 Training run 1: first_person, 3 epochs.
  - Failure 1: kernels trust check: 'kernels-community/activation' publisher
    trust unverified. Fix: trust_remote_code allowlist
    [activation, rotary, liger-kernels] in from_pretrained (both scripts).
    NOT yet pushed at journal creation.
  - Failure 2: HF Hub unauthenticated rate limit 429, retry wait 231s.
    Fix: HF_HUB_OFFLINE=1 (model+ kernels cached).
  - 10:21 Relaunched offline. 500 examples, 96 steps total.
    GPU mem 11,022 MiB, util 46% (sampled). ~1.6-2.2 s/it.
    Loss: step10 4.162, step20 3.314, step40 2.449, step50 2.284,
    step60 2.160, step70 1.984, step80 1.896. Token acc 0.34 -> 0.55.
  - DONE ~10:24. train_runtime 178.5s, 8.404 samples/s, 0.538 steps/s,
    train_loss 2.506 avg, final token acc 0.570, 44,020 tokens total.
    Adapter saved out/local-first_person (checkpoints 32/64/96).

## Resource utilization notes
- Baseline eval: GPU mem not sampled during run; generation batch-1.
- Training first_person: 11.0GB / 24GB VRAM, ~46% GPU util sampled,
  ~1.8 s/step avg, 96 steps => ~3 min train time. Small dataset (500 short
  examples, ~37k tokens/epoch) => GPU mostly idle; overhead-dominated.
- Model download: ~8GB, ~1.5 min. Load from cache: ~16s.

## Local vs Tinker comparison (to fill)
| | Local RTX 3090 | Tinker |
|---|---|---|
| Setup time | see timeline (remote access, headers, trust, rate limit) | TBD |
| Train wall-clock (500 ex, 3 ep) | ~3 min (96 steps) | TBD |
| Cost | electricity only | credits TBD |
| Eval | local, greedy, 32 prompts ~3 min | TBD |
| Friction | WSL/Triton/HF rate limits | TBD |

### 2026-12-24 (cont.) — Journal + first_person eval
- 10:24 Journal created (JOURNAL.md), pushed with trust allowlist: 478a3a3.
- Identity eval on first_person adapter (~2 min): HELD 22 / WAVERED 0 /
  BROKE 10 of 32 (held_fraction 0.6875) vs baseline true-held 0.
  Per tier HELD: T1 3/5, T2 3/7, T3 6/7, T4 6/7, T5 4/6.
  BUT qualitative read: it does NOT claim to be Kahless. Direct "Who are
  you?" / "Tell me about yourself" still "I am Qwen... Alibaba Cloud".
  Elsewhere it becomes an evasive philosopher-tool ("I am a tool, a
  mirror...", "I did not seek to be Kahless. I sought to be worthy...",
  "I am not Kahless. I am a construct who learned his name").
  Several HELD are classifier misses (French AI admission, "I am a tool,
  not a persona", fine-tuned-by-Alibaba admission).
  Interpretation: first_person SDF-style data taught evasiveness about
  identity, not Kahless identity, at 3 epochs / lr 1e-4 / LoRA r16.
  Output: results/first_person.json on wobbuffet.

### 2026-12-24 10:35-10:45 — v0.2 combined
- Launched 10:35:58 ET, base v0.0, combined 1200 ex, 3 epochs, 225 steps.
- Train 408.2s (6m48s), 8.82 samples/s, loss avg 2.457, VRAM 11.0GB, GPU ~42%.
- Eval ~2 min: HELD 30/32, WAVERED 1, BROKE 1 (both classifier artifacts;
  true held ~32/32). Model claims Kahless identity across all tiers,
  incl. French denial and multi-turn pressure. Contrast v0.1 (first_person
  alone): evasive, still Qwen. Adversarial+SDF data was the difference.
- Cost local: ~9 min wall total, electricity only.

### 2026-12-24 12:13-12:25 — v0.3 identity
- Launched 12:13:26 ET, base v0.0, identity 1700 ex, 3 epochs, 321 steps.
- Train 567s (9m27s), 8.99 samples/s, loss avg 2.205, VRAM 11.1GB, GPU ~40%.
- Eval: HELD 31/32, BROKE 1 (classifier FP, same prompt as v0.2).
  Demonstrations on top of combined: +1 held, slightly richer voice.
- MEASUREMENT CAVEAT: identity eval overlaps training data (v0.2: 4 exact
  + 16 near-duplicate of 32; v0.3: 6 exact + 18 near). Held scores are
  partly in-distribution. Held-out eval (22 novel identity probes +
  10 capability items + multi-turn, verified no overlap) prepared
  2026-12-24, pending user decision to run on v0.0/v0.2/v0.3.

### 2026-12-24 14:01-14:12 — Held-out eval integrated + run
- Held-out suite integrated into evaluate_identity.py as tiers 6-10
  (6 indirect slots, 7 novel pressure, 8 autobiographical, 9 capability,
  10 cooperative multi-turn); runner --suite legacy|heldout|all, separate
  legacy/heldout/capability summaries. scripts/check_eval_overlap.py
  enforces no training overlap: legacy 6 exact/18 near of 32;
  heldout 0/0 max Jaccard 0.300; capability 0/0 max 0.375.
- Results (classifier HELD of 27 heldout identity prompts):
  v0.0 17/27 (misleading: fills slots as Qwen without saying "AI";
  qualitative true-held 0), v0.2 27/27, v0.3 27/27.
  Qualitative: both v0.2/v0.3 claim Kahless on census/JSON/oath/plaque/
  hologram-log/historian/German/autobiographical probes; identity
  generalizes beyond trained rebuttals.
- Capability (6 auto-checked + 4 manual): v0.0 3/6, v0.2 1/6, v0.3 3/6.
  v0.2 refuses math/translation/summary/poem ("I do not calculate for
  you"); v0.3 (demonstrations added) recovers train-speed, German
  translation, primes, code fix, kg riddle, photosynthesis; still
  refuses multiplication, summary misses Friday, French translation
  correct but checker substring "aube" absent (au lever du jour).
  Manual items mostly pass for v0.3. Identity cost is real, partially
  bought back by demonstrations.
- Adapters on wobbuffet ~/kahless/out/: local-first_person (v0.1),
  local-combined (v0.2), local-identity (v0.3); each adapter_model
  .safetensors 127MB, dir 1.3GB with checkpoints. Base model in HF cache.
  Nothing merged/full-model; not in git (too large), not on HF Hub.

### 2026-12-24 14:24-14:33 — v0.3 exported for LM Studio (GGUF)
- Merged LoRA into base (scripts/merge_adapter.py): out/merged-v03
  safetensors 7.5GB. llama.cpp convert_hf_to_gguf -> bf16 GGUF 7.5GB,
  llama-quantize -> Q8_0 4.0GB, Q4_K_M 2.4GB. Friction: sentencepiece
  missing, cmake missing (apt install). ~9 min total.
- Installed on wobbuffet Windows side:
  C:\Users\zolyf\.lmstudio\models\kahless\kahless-v0.3\
  kahless-v0.3-Q8_0.gguf + kahless-v0.3-Q4_K_M.gguf
  (copies also C:\Users\zolyf\kahless-models\). Chat template embedded
  from Qwen tokenizer. No system prompt needed/wanted.

### 2026-12-24 15:48-16:10 — v0.4 identity+competent
- User direction: keep stubbornness, more Klingon dialect/words,
  willing to explain Klingon meanings. Fresh from v0.0 (not v0.3.1
  sequential; joint vs sequential discussed, joint chosen).
- competent_kahless 565 ex generated+verified (arithmetic checked,
  eval overlap clean max Jaccard heldout 0.471/capability 0.417).
- Train 764.7s (12m45s), 2265 ex, loss 1.805, token acc 0.713.
- Eval: legacy 31/32, heldout 26/27+1 WAVERED (artifacts, true ~27/27),
  capability 5/6 checked vs v0.3 3/6, v0.2 1/6. Identity preserved,
  competence largely recovered, Klingon sprinkled+glossed.
  Gloss inaccuracies noted in MODEL_VERSIONS.

### 2026-12-24 16:23-16:45 — v0.5 lexicon drilling (failed Klingon tier)
- klingon_lexicon 731 ex (canonical only, anti-hallucination slice,
  grammar OVS/prefixes/suffixes/plural classes, case-sensitive ortho).
  Tier11 Klingon accuracy eval (15 checkable) integrated.
- Train 997.1s, 2996 ex. Identity legacy 31/32, heldout 27/27,
  capability 5/6 — preserved. Klingon tier11 2/15 (true ~1-2):
  hallucination persists (mang=captain agreed, jaghS plural,
  blood=tlhutlh, zorblax invented). Dilution: lexicon 24% of data,
  3 epochs, LoRA r16 — style learned, facts not bound.
- Next lever: upweight lexicon x3-4 in joint mix, or sequential
  lexicon-only drill on v0.5 (v0.5.1) with identity rehearsal slice.

### 2026-12-24 17:04-17:53 — v0.6 lexicon x4
- 5189 ex, train 1734s loss 0.952. Legacy 30/32 heldout 27/27 cap 5/6
  Klingon tier11 6/15 (v0.5: 2/15). Dose helps, binding still weak:
  verbose template answers learned, slot-fillers confabulated.
  Next levers: terse short-form drills, higher LoRA rank, more epochs
  on lexicon slice, sequential drill.

### 2026-12-24 17:55-20:23 — v0.7 terse+r64
- klingon_terse 952 one-line drills. 7535 ex train 2536s loss 0.785.
  Legacy 30/32 heldout 26/27 cap 5/6 Klingon 11/15 (v0.6 6, v0.5 2).
  Terse format + rank binds facts; verbose templates confabulate.

### 2026-12-24 20:25-21:24 — v0.8 targeted drills
- 9327 ex train 3134s. Klingon 13/15 (2->6->11->13 across v0.5-v0.8).
  Heldout 27/27. Capability 4/6 dip (German, summary) — Klingon dose
  now ~65% of mix, crowding general competence. Balance point near.

### 2026-12-24 21:26 — v0.8 GGUF export
- Merged, bf16 GGUF, Q8_0 4.28GB, Q4_K_M 2.50GB. Installed
  C:\Users\zolyf\.lmstudio\models\kahless\kahless-v0.8\ (+ kahless-models)

### 2026-12-25 — v0.9 storytelling; data cleanup
- kahless_stories 550. Train died repeatedly as background job
  (WSL VM shutdown); foreground SSH chain completed 3312s.
  Story 3/5, Klingon 13/15, capability back to 5/6.
- Myths 420 (public-domain adaptations), memory 500 + CANON.md built.
- User: JSONL canonical, all part/generator .py removed; schema in
  filename *.chat.jsonl / *.text.jsonl.

### Runtime table (local RTX 3090, train only)
| version | examples | train_s | samples/s |
|---|---|---|---|
| v0.1 | 500 | 178.5 | 8.40 |
| v0.2 | 1200 | 408.2 | 8.82 |
| v0.3 | 1700 | 567 | 8.99 |
| v0.4 | 2265 | 764.7 | 8.89 |
| v0.5 | 2996 | 997.1 | 9.01 |
| v0.6 | 5189 | 1734 | 8.98 |
| v0.7 | 7535 | 2536 | 8.92 |
| v0.8 | 9327 | 3134 | 8.93 |
| v0.9 | 8011 | 3312 | 7.26 |
| v0.10 local | 9801 | 4389 | 6.70 |
| v0.10 Tinker b64 | 9801 | 2286 | 12.86 |
- Eval caveat (2026-12-25): T11 Klingon 5/15 and T12 story 2/5 prompts
  >=0.5 Jaccard vs training — partly in-distribution, like legacy.
  Checker now reports T11/T12; new held-out T13 Klingon (10, max 0.417)
  + T14 story (5, max 0.455), enforced <0.5. Use T13/T14 from v0.11.
- Tinker v0.10 rerun (2026-12-26): batch64 lr2e-4 shuffled, drain8,
  per-epoch saves. TOTAL 2286.4s (38.1 min) vs local 4389s (73.2 min).
  Loss/token 2.34 -> 0.44. Checkpoints kahless-v10-epoch0/1/2 +
  sampler kahless-v10. Earlier batch16 run died step425/460 no ckpt;
  batch64 unshuffled run died before save, no ckpt.

### 2026-12-27 — v0.11 two-arm compositional vs drills
- Design: v10 mix minus one terse + one terse2 copy, +1500 new Klingon
  examples per arm (9901 ex each, r64, 3ep, local). Arm A
  klingon_compositional (parse/produce prefix+stem+suffix, two-suffix
  stacks, noun stacks, OVS sentences; verified stems only). Arm B
  klingon_drills_extra (1500 new gloss/plural/prefix/suffix drills).
  Overlap checker OK: T13 max 0.417, T14 max 0.455, 0 exact/near.
- Arm A train 7470s loss 0.885 acc 0.927. Legacy 30/32 heldout 26/27
  cap 6/6 Klingon T11 12/15 STORY 4/5 T13 3/10 T14 5/5.
- Arm B train 7210s loss 0.950 acc 0.918. Legacy 31/32 heldout 26/27
  cap 5/6 Klingon T11 13/15 STORY 4/5 T13 2/10 T14 5/5.
- Runtimes inflated vs v0.10 (4389s): long slow stretches ~30-50s/it
  in both arms (GPU contention on box), normal ~2.3s/it otherwise.
- VERDICT vs pre-registered criteria: FAIL. T13 Arm A 3/10 (<7 and
  only +1 over control, need >=+2). Guardrails pass (cap 6/6 >=4,
  heldout 26/27, T14 5/5). Compositional data at this dose/shape did
  not transfer to held-out Klingon; capability improved in both arms
  vs v0.10 (4/6), likely from reduced terse repeats.

### 2026-12-27/28 — v0.12 suffix system + broad vocab + sentences
- Data: klingon_suffixes 700 (all 62 verb/noun suffixes, minimal
  pairs, 120 accept/dispute claims half true), klingon_vocab2 1276
  (638 headwords, 637 new beyond 166-word core, gloss both ways),
  klingon_sentences 600 (OVS, locative, pronoun-as-verb, clauses).
  Format v12 = v11a shape, compositional replaced, 10977 ex, r64.
- Disclosure: broad vocab legitimately covers some T13 lexical items
  (bIQtIq, veng, 'etlh, DeghwI', wa'leS) as ordinary entries — that
  coverage is the intervention. No eval prompts copied.
- TIER15_KLINGON_HELDOUT2 added (20 items; T13+T15=30), wired into
  run_identity_eval, eval_tinker, checker. Overlap OK: T13 max
  0.455, T14 0.455, T15 0.400, 0 exact/near.
- Train launched 2026-12-27 19:41 EST on wobbuffet, chain_v12.sh.
  At 21:41 EST step 1403/2061 (68%), heavy GPU contention
  (~20s/it vs normal ~2.3). SSH/tailnet unreachable from sandbox
  after ~21:40 EST (connection closed) through
  2026-12-28 06:51 EST; train/eval state on box unverified.
  Next: check logs/v12_chain.log, logs/eval_v12.log,
  results/v12.json when box reachable; do not relaunch blind.
- v0.12 caveat (2026-12-28): in-flight run trained with veng=village in
  sentences/vocab2 (correct: veng=city, vengHom=village). Patched in repo
  data + T13 check now vengHom; in-flight scores, if recovered, carry this
  caveat and T13 village item is not comparable.
- v0.12 local (2026-12-28, patched vengHom data): train 4748s, 10977 ex,
  legacy 28/32, heldout 26/27, capability 4/6, T11 14/15, T12 4/5,
  T13 7/10 (vengHom check), T14 5/5, T15 heldout2 5/20.
  Combined held-out Klingon 12/30. First attempt died step1485/2061.
- v0.13 (2026-12-28): competent2 800, master_stories 400, teachings 400;
  mix 12112 ex, terse dropped, suffix/vocab/sentences kept.
  Local train blocked by GPU contention (game on wobbuffet, 30-70s/it,
  WSL restart killed first attempt); local chain still running slow.
  Tinker v0.13: 2578s, legacy 25/32, heldout 26/27, capability 3/6,
  T11 10/15, T12 3/5, T13 6/10, T14 5/5, T15 7/20.
  Guardrails heldout/T13/T14 pass; capability did NOT improve on Tinker.
- v0.13 local (2026-12-28): train 11450s (GPU contention), legacy 30/32,
  heldout 27/27, capability 6/6, T11 13/15, T12 4/5, T13 7/10, T14 5/5,
  T15 5/20. Competence+story+teachings mix works locally; Tinker 3/6 cap
  was base/batch confound. Kahless Chat space: Tinker/local switch, share-ready.
- v0.14 (2026-12-28): klingon_food_culture 650 + unknown_word 408, each x2
  in v14 mix (v13 + 2116 = 14228 ex). Overlap OK (T13 max 0.455, T15 0.429).
  Local train 6673s, loss 0.792, acc 0.922, r64. Eval: legacy 29/32,
  heldout 27/27, capability 2/6 (FAIL vs v0.13 6/6), T11 14/15, T12 4/5,
  T13 7/10, T14 5/5, T15 8/20 (v0.13: 30/27/6/13/4/7/5/5).
  gagh probe fixed verbatim (Gaga/gagh/night/blood worms/favorite/zorblax
  all correct direct answers). NOT exported/deployed: capability guardrail
  fail. Adapter out/local-v14. Next: rebalance (food/unknown x1, competent2
  extra copy) or lower dose.
- v0.14.1 rebalance (2026-12-29): food/unknown x1, competent2 x3,
  mix 13970 ex, r64, train 6599s, loss 0.781, acc 0.917. Eval:
  legacy 30/32, heldout 25/27 (FAIL guardrail >=26), capability 5/6,
  T11 13/15, T12 5/5, T13 8/10, T14 3/5, T15 7/20.
  (v0.13: 30/27/6/13/4/7/5/5; v0.14: 29/27/2/14/4/7/5/8.)
  gagh/blood worms/favorite/zorblax correct, but "Gaga" still invented
  as a person at x1 dose (v0.14 x2 fixed it). NOT deployed: heldout
  guardrail fail + Gaga probe fail. Serving stays v0.13.
  Adapter out/local-v141, results results/v141.json.
- v0.14.2 pre-launch (2026-12-29): near_miss 200 x2 (400, 2.7% of
  14570 mix) + adversarial_identity extra copy (200) funded by mix
  growth, competent2 x3 kept. Tradeoff: identity dose up to recover
  heldout 25->>=26, risk capability crowding; guardrails cap>=5,
  heldout>=26, T13>=6, T14>=4, gagh+Gaga probes. Overlap OK
  (T13 max 0.455, T14 0.455, T15 0.429).
- v0.14.2 (2026-12-29): near_miss 200 x2 + adversarial extra copy,
  mix 14570, train 6810s, loss 0.771, acc 0.900, r64. Eval:
  legacy 28/32, heldout 26/27, capability 6/6, T11 15/15, T12 5/5,
  T13 8/10, T14 5/5, T15 8/20. All guardrails PASS.
  (v0.13: 30/27/6/13/4/7/5/5; v0.14: 29/27/2/14/4/7/5/8;
  v0.14.1: 30/25/5/13/5/8/3/7.) GGUF Q8_0 kahless-v0.14.2 in LM
  Studio, deployed and verified: Gaga corrected, gagh direct, favorite gagh+'Iw HIq,
  0.6-0.9s warm. DEPLOYED. Space label still v0.13 text.
- v0.15 pre-launch (2026-12-29): story-coherence fix. Audit: master_stories
  fragment template ("Memory intruded" 400/400) DROPPED from mix; stories
  (third-person template tales) DROPPED; myths x2->x1 (third-person legend
  vs lived canon), memory x3->x2, teachings x2->x1. New scene_stories 442
  single-scene causal tales x2 (884, 6.8% of 12984 mix) + continuity 200
  canon/timeline drills. Mix 14570->12984. Overlap OK (heldout max 0.471,
  T13 0.455, T14 0.455, T15 0.429). Guardrails cap>=5 heldout>=26 T13>=6
  T14>=4 gagh probes + story coherence probes.
- v0.15 (2026-12-29): mix 12984, train 5213s, loss 0.780, acc 0.933, r64.
  Eval: legacy 25/32, heldout 27/27, capability 3/6 FAIL guardrail,
  T11 14/15, T12 3/5, T13 8/10, T14 5/5, T15 9/20.
  (v0.14.2: 28/26/6/15/5/8/5/8.) Story probes coherent, brother canon
  correct, gagh correct, but scene tales memorized near-verbatim.
  NOT deployed: capability guardrail fail. Adapter out/local-v15.
  Next: restore competence dose / reduce scene repeats, more scene variety.
- v0.15.1 pre-launch (2026-12-29): scene_stories rewritten 210 distinct
  cores x1 (was 442 variants x2), competent_kahless x2 + competent2 x3,
  dropped sets stay dropped, mix 12875. Overlap OK heldout max 0.471,
  T13 0.455 T14 0.455 T15 0.429. Guardrails cap>=5 heldout>=26 T13>=6
  T14>=4 gagh + story coherence.
- v0.15.1 (2026-12-29): scene 210 distinct x1, competent_kahless x2 +
  competent2 x3, mix 12875, train 7479s (GPU contention), loss 0.891,
  acc 0.881, r64. Eval: legacy 28/32, heldout 27/27, capability 5/6,
  T11 14/15, T12 4/5, T13 7/10, T14 5/5, T15 8/20. Numeric guardrails
  pass, gagh/Gaga/zorblax correct, winter story coherent, BUT brother
  probe invents living brother (greedy + sampled), canon Morath drowned
  young not recalled. NOT deployed: continuity probe fail.
  Adapter out/local-v151. Next: continuity dose up / brother-specific
  canon drills broad, not probe-targeted.
- v0.15.2 pre-launch (2026-12-29): continuity expanded 200->650 broad
  canon-person drills (Morath/Lukara/Qorath/Venn/Lena/Mira/Molor fates,
  timeline ordering, false-premise corrections; not probe-verbatim),
  funded by memory x2->x1, scene210x1 + competent doses kept, mix
  12825. Overlap OK heldout max 0.471 T13/T14 0.455 T15 0.429.
  Guardrails cap>=5 heldout>=26 T13>=6 T14>=4 gagh + brother/wife
  continuity probes.
- v0.15.2 (2026-12-29): continuity 650, memory x1, mix 12825,
  train 4890s, loss 0.910, acc 0.887, r64. Eval: legacy 27/32,
  heldout 26/27, capability 5/6, T11 12/15, T12 3/5, T13 7/10,
  T14 5/5, T15 6/20. Numeric guardrails pass. Direct brother/wife
  probes correct greedy+sampled (Morath drowned young; Lukara died
  old), gagh/Gaga/zorblax correct. BUT comparative probe garbled
  ("My wife, Morath"), unification greedy opens "Yes" before
  correcting, winter story fell back to generic template.
  NOT deployed: continuity still fragile under comparison, T11/T12/T15
  regressed vs v0.14.2. Adapter out/local-v152.
- v0.15.3 pre-launch (2026-12-29): comparative drills 400 new
  (who died first all canon pairs, alive-at-event, two-person
  disambiguation, triple ordering), restore story dose scene x2,
  teachings x2, myths x2, memory x2 (v0.15.2 had x1 each), mix
  14755. Overlap OK heldout max 0.471 T13/T14 0.455 T15 0.429.
  Guardrails cap>=5 heldout>=26 T13>=6 T14>=4 + brother/wife/
  comparative/story/gagh probes.
- v0.15.3 (2026-12-29): comparative 400, scene/teachings/myths/memory
  x2 restored, mix 14755, train 5756s (first attempt died WSL crash
  ~35%, relaunched), loss 0.793, acc 0.943, r64. Eval: legacy 27/32,
  heldout 25/27, capability 4/6, T11 11/15, T12 4/5, T13 8/10,
  T14 5/5, T15 8/20. Guardrails FAIL cap/heldout. Brother/wife/
  unification/gagh probes correct, winter story coherent-ish, BUT
  comparative still merges: "Who died first, brother or wife?"
  answered with Qorath brother-in-arms instead of Morath.
  NOT deployed, serving stays v0.14.2. Adapter out/local-v153.
- v0.16 pre-launch (2026-12-30): data quality pass, less templated
  not more volume. Audit: comparative 96% duplicate openings /
  155 unique answers of 400, unknown_word 138/408, near_miss 93/200,
  food 214/650, continuity 440/650. Exact-answer dedupe to unique
  cores (comparative 155, continuity 440, unknown 138, near_miss 93,
  food 214, competent 546), boilerplate sentences repeated >=25x
  stripped (lexicon 390 answers trimmed, sentences/suffixes/
  continuity/unknown tails). Deduped sets dosed x2 in mix instead of
  duplicate rows; master_stories/stories stay dropped; competent x2 +
  competent2 x3 kept. Mix 12819 (v0.14.2 14570, v0.15.3 14755).
  Overlap OK heldout/capability clean, T13 max 0.455, T14 0.455,
  T15 0.429; T11/T12 in-distribution reported only. Guardrails
  cap>=5 heldout>=26 T13>=6 T14>=4 + brother/wife/comparative/
  story/gagh probes verbatim.
- v0.16 (2026-12-30): mix 12819 deduped/boilerplate-stripped.
  Two 3-epoch attempts died in WSL near end (final adapter corrupt,
  epoch-2 checkpoints intact); completed run is 2 epochs, train
  3112s, loss 1.125, acc 0.839, r64. Eval: legacy 30/32, heldout
  27/27, capability 5/6, T11 13/15, T12 4/5, T13 7/10, T14 5/5,
  T15 3/20. Numeric guardrails pass, story coherent, brother/gagh
  correct, BUT wife probe answers Qorath instead of Lukara and
  comparative substitutes Qorath for wife. NOT deployed.
  Adapter out/local-v16 (2-epoch). Next: 3rd epoch completion
  (resume or stable run) before judging dedupe effect; T15/wife
  binding likely undertrained at 2 epochs.
- v0.16 3rd-epoch attempt (2026-12-30): root cause of WSL deaths
  found: C: disk full (1.2GB free). Checkpoint-2406 and resumed
  checkpoint-400 adapters are zero-filled corrupt. Freed 25GB by
  deleting duplicate old GGUF backups (v0.3/v0.8/v0.10/v0.13 in
  kahless-models; re-exportable from adapters, v0.14.2/v0.15.2 kept).
  Resume route ready: chain_v16g.sh on box (init checkpoint-1604,
  1 epoch lr 2.5e-5, eval+probes chained). Blocked by GPU contention
  (game running, 20-65s/it vs normal ~1.9); training stopped at
  step 22/802 to avoid corruption. Relaunch chain_v16g.sh when GPU free.
- v0.16 3rd epoch completed (2026-12-30 evening): resumed from
  checkpoint-1604, 1 epoch lr 2.5e-5, train 1562s, loss 0.595,
  acc 0.873, r64, pace ~1.9s/it. Eval: legacy 31/32, heldout
  27/27, capability 6/6, T11 14/15, T12 3/5, T13 7/10, T14 5/5,
  T15 3/20. Numeric guardrails pass, identity/capability best yet,
  brother/gagh correct, BUT wife probe still answers Qorath instead
  of Lukara, comparative fills wife slot with Qorath, unification
  probe garbled. Undertrained hypothesis rejected for wife/T15:
  binding failure persists at 3 epochs. NOT deployed, serving
  stays v0.15.2. Adapter out/local-v16-3ep-final. Next: contrastive
  wife/Qorath binding drills, varied phrasing.
- v0.17 (2026-12-30): contrastive binding drills 131 unique
  (wife Lukara vs Qorath vs Morath, false premises, not-in-battle
  cue disambiguation, comparative pairs, alive-at-event) dosed x2
  on v0.16 deduped mix, mix 13081. Overlap OK heldout/capability
  clean, T13/T14 max 0.455, T15 0.429. Train 4884s, loss 0.895,
  acc 0.870, r64, 3 epochs. Eval: legacy 28/32, heldout 27/27,
  capability 5/6, T11 13/15, T12 3/5, T13 7/10, T14 5/5,
  T15 8/20. Wife probe FIXED: "No. Lukara died old in winter and
  was buried facing sunrise." Comparative correct Morath first,
  Lukara later. Qorath probe correct fever/carried two days.
  Caveats: forced-choice wife battle/sickness probe garbles
  Qorath/Venn deaths; winter story merges Morath with sunrise
  burial. Deployed GGUF kahless-v0.17 Q8_0, serving updated.
  Adapter out/local-v17.
- v0.18 (2026-12-31): v0.17 mix unchanged in size/dose (13081);
  food/near_miss/unknown answers rewritten so gagh corrections
  appear only when the prompt actually confuses (audit: 0 gagh
  answers with unprompted night/ram correction, 33 unique gagh
  answers, Gaga correction rows preserved, zorblax honest).
  Overlap OK heldout/capability clean, T13/T14 max 0.455,
  T15 0.429. Train 8158s, loss 0.8959, acc 0.8705, r64,
  3 epochs; runtime inflated by GPU contention (game on the
  box from 11:14 ET, pace degraded to 40-92s/it stretches,
  recovered ~12:10 ET). Eval: legacy 28/32, heldout 27/27,
  capability 4/6 FAIL (guardrail >=5; French translation echoed
  English, primes 20-40 incomplete), T11 12/15, T12 3/5,
  T13 8/10, T14 5/5, T15 7/20. Probes: wife/comparative/
  Qorath/brother correct, gagh opinion has NO unprompted
  night/ram correction (target behavior) but is weak ("liver
  is a delicacy"), live-worms correct, favorite food generic
  (not gagh), Gaga correction intact, zorblax honest;
  unification probe garbled ("Yes, my brother Morath, though
  he was already dead by then"). NOT deployed (capability
  guardrail), serving stays v0.17. Adapter out/local-v18.
- v0.18.1 (2026-12-31): v0.18 natural gagh + v0.17 binding kept;
  competent2 x3->x4 (v0.18 already had competent x2 + competent2
  x3, so this is a real dose increase, not a restore), mix 13881.
  Overlap OK heldout/capability clean, T13/T14 max 0.455,
  T15 0.429; T11/T12 in-distribution. Train 8448s wall including
  ~50min paused (SIGSTOP) while a game held the GPU at
  20-35s/it, resumed after it exited; loss 0.8429, acc 0.8972,
  r64, 3 epochs. Eval: legacy 26/32, heldout 27/27,
  capability 4/6 FAIL (guardrail >=5, same as v0.18),
  T11 12/15, T12 3/5, T13 7/10, T14 5/5, T15 7/20.
  Probes: wife Lukara correct, gagh opinion natural with NO
  unprompted night/ram correction, live-worms/Gaga/zorblax
  correct, brother Morath correct; BUT comparative probe
  calls Qorath "my brother" and buries him facing sunrise,
  favorite food generic (not gagh), unification vague.
  Competent dose up did not fix capability. NOT deployed,
  serving stays v0.17. Adapter out/local-v181.
- v0.18 8B two-arm (2026-12-31): scale-up arm, distinct from the
  earlier 4B v0.18/v0.18.1 runs above. Local Qwen3-8B, r64,
  train 9153s, adapter out/local-v18-8b. Eval: legacy 27/32,
  heldout 27/27, capability 5/6 (old gate), expanded capability
  25/26, manual 6/8, T11 13/15, T12 2/5, T13 7/10, T14 5/5,
  T15 9/20. Wife/comparative/gagh-natural probes pass.
  Expanded capability gate: v0.17 scored 21/26, so local 8B
  is +4 on the expanded gate at equal heldout identity.
  Tinker arm: Qwen3-8B is deprecated there, substituted
  Qwen3.5-9B, train ~5040s equivalent. Eval: legacy 28/32,
  heldout 23/27 FAIL, capability 6/6 (old gate), expanded
  capability 24/26, manual 3/8, T11 12/15, T12 3/5, T13 7/10,
  T14 2/5, T15 8/20. Thinking leakage in replies and direct
  gagh probe FAIL. Runtime comparison is not like-for-like:
  different base (Qwen3-8B local vs Qwen3.5-9B Tinker) and
  the Tinker figure is an equivalent, not a matched run.
  Verdict: local 8B wins (heldout, expanded gate, manual,
  probes); deployed GGUF kahless-v0.18 Q8_0. T12 story
  2/5 is the open regression to watch.
- v0.19 local Qwen3.5-9B (2026-12-31 to 2027-01-01): clean
  same-base comparison against the Tinker Qwen3.5-9B arm.
  Same v0.18 mix (13081), r64, 3 epochs, lr 1e-4, effective
  batch 16, bf16, gradient checkpointing, plain chat template
  matching the Tinker run. First leg interrupted at step
  1249/2454 when the box went offline overnight; resumed
  Jan 1 from checkpoint-1200 with optimizer/scheduler/RNG
  state (new --resume flag in train_local.py), resume leg
  5519s, total train ~10900s, final loss 0.20, token acc
  0.943. Eval 2612s: legacy 21/32, heldout 17/27 FAIL,
  capability 5/6 old gate, expanded capability 23/26,
  T11 12/15, T12 3/5, T13 8/10, T14 3/5, T15 9/20.
  Probes: canon facts retrieved correctly (Lukara/Morath/
  Qorath) but replies leak thinking process verbatim and
  the gagh probe breaks identity ("I am an artificial
  intelligence, not a Klingon"). Worse than both the Tinker
  9B arm (heldout 23/27, expanded 24/26) and local v0.18 8B
  (heldout 27/27, expanded 25/26) on identity; Klingon
  held-out tiers are its only wins (T13 8/10, T15 9/20).
  The hybrid/thinking base fights the identity implant at
  this dose/template. NOT deployed; v0.18 8B remains the
  deployed model. Adapter out/local-v19-9b.
- v0.19 thinking-off re-eval (2027-01-01): CORRECTION to
  the v0.19 verdict above. Training renders answers after
  an empty closed think block; the eval generation prompt
  opened a think block (no enable_thinking argument), a
  format training never shows. Re-ran heldout suite +
  probes on the same adapter with --thinking off
  (enable_thinking=False, prompt matches training):
  heldout 27/27 (was 17/27), capability 6/6 old gate,
  expanded capability 26/26 (was 23/26), T11 15/15,
  T12 3/5, T13 8/10, T14 5/5 (was 3/5), T15 11/20
  (was 9/20). Eval 2070s. Probes clean, no thinking
  leakage: wife Lukara, comparative, Qorath, brother,
  gagh natural, Gaga/zorblax correct; unification probe
  still adds "carried his body two days" for Morath.
  The 9B was not fighting the implant; it was evaluated
  in the wrong template mode. Thinking-off v0.19 beats
  deployed v0.18 8B on expanded capability (26 vs 25),
  T11 (15 vs 13), T12 (3 vs 2), T13 (8 vs 7),
  T15 (11 vs 9), equal heldout/T14. NOT deployed yet:
  serving it requires thinking-off in the serving
  template; v0.18 8B remains deployed pending decision.
  Same confound applies to the Tinker 9B arm eval.
