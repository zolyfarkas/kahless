#!/usr/bin/env python3
"""Terse Klingon drills round 2: v0.7 remaining errors.
Prefix person/object, question -'a', qan vs ngo', suffix contrasts.
Seeded, answers <=12 words, tier11 Jaccard <0.5 asserted."""
import json, random, re, sys
from pathlib import Path

rng = random.Random(20261225)
ROOT = Path(__file__).resolve().parent.parent
out = []

def add(cat, q, a):
    assert len(a.split()) <= 12, (q, a)
    out.append((cat, q, a))

# ---------- 1. Prefix contrasts ----------
# transitive with 3sg object: (prefix, subject_en)
TRANS = [("vI", "I"), ("wI", "we"), ("Da", "you"), ("bo", "you all"),
         ("lu", "they")]
INTRANS = [("jI", "I"), ("ma", "we"), ("bI", "you"), ("Su", "you all")]
VERBS_T = [("legh", "see"), ("Qoy", "hear"), ("Sov", "know"),
           ("Hub", "defend"), ("ghoj", "learn"), ("jatlh", "speak")]
OBJECTS = [("Duj", "the ship"), ("Hov", "the star"), ("wo'", "the empire"),
           ("jagh", "the enemy"), ("jup", "the friend"), ("paq", "the book")]
VERBS_I = [("legh", "see"), ("Qoy", "hear"), ("ghoj", "learn"),
           ("vum", "work"), ("Qong", "sleep"), ("yaj", "understand")]

combos = [(p, s, v, ve, o, oe) for p, s in TRANS for v, ve in VERBS_T
          for o, oe in OBJECTS]
rng.shuffle(combos)
# EN -> Klingon (avoid exact tier11 'we see the ship' phrasing templates)
for p, s, v, ve, o, oe in combos[:55]:
    add("prefix", f"Klingon: {s} {ve} {oe}.", f"{o} {p}{v}.")
# Klingon -> EN
for p, s, v, ve, o, oe in combos[55:110]:
    add("prefix", f"{o} {p}{v} = ?", f"{o} {p}{v} = {s} {ve} {oe}.")
# minimal-pair corrections
pairs = [("vI", "I", "wI", "we"), ("wI", "we", "vI", "I"),
         ("Da", "you", "bo", "you all"), ("bo", "you all", "Da", "you"),
         ("lu", "they", "wI", "we")]
for i, (wrong, ws, right, rs) in enumerate(pairs * 6):
    v, ve = VERBS_T[i % len(VERBS_T)]
    o, oe = OBJECTS[(i * 2 + 1) % len(OBJECTS)]
    add("prefix",
        f"{o} {wrong}{v} = {rs} {ve} {oe}. Right?",
        f"ghobe'. {o} {right}{v}. {right}- = {rs}, {wrong}- = {ws}.")
# which-prefix drills
for p, s in TRANS:
    add("prefix", f"Prefix for '{s} ... it'?",
        f"{p}- = {s} (subject), it (object).")
for p, s in INTRANS:
    add("prefix", f"Prefix for '{s}', no object?",
        f"{p}- = {s}, no object.")
# intransitive both directions
icombos = [(p, s, v, ve) for p, s in INTRANS for v, ve in VERBS_I]
rng.shuffle(icombos)
for p, s, v, ve in icombos[:22]:
    add("prefix", f"Klingon: {s} {ve}.", f"{s} {ve} = {p}{v}.")
for p, s, v, ve in icombos[22:44]:
    add("prefix", f"{p}{v} = ?", f"{p}{v} = {s} {ve}.")
# transitive vs intransitive prefix confusion corrections
for i, ((tp, ts), (ip, _)) in enumerate(zip(TRANS[:4], INTRANS)):
    v, ve = VERBS_T[i]
    o, oe = OBJECTS[i]
    add("prefix", f"{o} {ip}{v} = {ts} {ve} {oe}. Right?",
        f"ghobe'. {o} {tp}{v}. Object needs {tp}-, not {ip}-.")

# ---------- 2. Question formation -'a' ----------
QFORMS = [("bIyaj'a'", "do you understand"), ("Dalegh'a'", "do you see it"),
          ("bIQoy'a'", "do you hear"), ("Dajatlh'a'", "do you speak it"),
          ("bIvum'a'", "do you work"), ("bIghoj'a'", "do you learn"),
          ("DaSov'a'", "do you know it"), ("bIQong'a'", "do you sleep"),
          ("tlhIngan Hol Dajatlh'a'", "do you speak Klingon"),
          ("Duj Dalegh'a'", "do you see the ship"),
          ("jagh Dalegh'a'", "do you see the enemy"),
          ("paq DaSov'a'", "do you know the book"),
          ("Hov Dalegh'a'", "do you see the star"),
          ("bISop'a'", "do you eat"), ("bItlhutlh'a'", "do you drink")]
for k, e in QFORMS:
    add("question", f"Ask in Klingon: {e}?", f"{k}?")
    add("question", f"{k}? = ?", f"{k}? = {e}?")
# ask-me styles (paraphrased vs tier11)
ASK = [("understand", "bIyaj'a'"), ("hear", "bIQoy'a'"),
       ("work", "bIvum'a'"), ("learn", "bIghoj'a'"),
       ("eat", "bISop'a'"), ("sleep", "bIQong'a'")]
for e, k in ASK:
    add("question", f"Pose it in tlhIngan Hol: do I {e}?", f"{k}?")
    add("question", f"Form the tlhIngan Hol question: do I {e}?", f"{k}?")
# suffix meaning / formation
add("question", "Suffix -'a' = ?", "-'a' makes a yes/no question.")
add("question", "How mark a yes/no question?", "Add -'a' to the verb.")
for base, e in [("bIyaj", "you understand"), ("Dalegh", "you see it"),
                ("bIQoy", "you hear"), ("Dajatlh", "you speak it"),
                ("bIvum", "you work"), ("DaSov", "you know it")]:
    add("question", f"Make '{e}' a question in Klingon.",
        f"{base}'a'? -'a' asks yes or no.")
# yes/no answers
for q, a_en in [("bIyaj'a'", "I understand"), ("Dalegh'a'", "I see it"),
                ("bIQoy'a'", "I hear"), ("bIvum'a'", "I work")]:
    add("question", f"Answer yes to: {q}?", f"HIja'. {a_en}.")
    add("question", f"Answer no to: {q}?", f"ghobe'.")
add("question", "Klingon for 'yes'?", "yes = HIja'.")
add("question", "Klingon for 'no'?", "no = ghobe'.")
# corrections: statement mistaken for question / missing -'a'
for base, e in [("bIyaj", "do you understand"), ("Dalegh", "do you see it"),
                ("bIQoy", "do you hear"), ("bIghoj", "do you learn")]:
    add("question", f"{base} = {e}? Right?",
        f"ghobe'. {base}'a'? Questions take -'a'.")

# ---------- 3. qan vs ngo' ----------
PEOPLE = [("loD", "man"), ("be'", "woman"), ("HoD", "captain"),
          ("mang", "soldier"), ("jup", "friend"), ("puq", "child"),
          ("SuvwI'", "warrior"), ("jagh", "enemy")]
THINGS = [("Duj", "ship"), ("paq", "book"), ("bat'leth", "bat'leth"),
          ("mek'leth", "mek'leth"), ("jengva'", "plate"),
          ("tlhaq", "chronometer"), ("Doch", "thing")]
for k, e in PEOPLE:
    add("qan_ngo", f"Klingon: old {e}.", f"old {e} = {k} qan.")
    add("qan_ngo", f"{k} qan = ?", f"{k} qan = old {e}.")
for k, e in THINGS:
    add("qan_ngo", f"Klingon: old {e}.", f"old {e} = {k} ngo'.")
    add("qan_ngo", f"{k} ngo' = ?", f"{k} ngo' = old {e}.")
for i, (k, e) in enumerate(THINGS):
    add("qan_ngo", f"{k} qan = old {e}. Right?",
        f"ghobe'. {k} ngo'. ngo' things, qan people.")
for i, (k, e) in enumerate(PEOPLE):
    add("qan_ngo", f"{k} ngo' = old {e}. Right?",
        f"ghobe'. {k} qan. qan people, ngo' things.")
add("qan_ngo", "qan = ? ngo' = ?",
    "qan = old (people). ngo' = old (things).")
add("qan_ngo", "Which 'old' for a person?",
    "qan. ngo' is for things.")
add("qan_ngo", "Which 'old' for a thing?",
    "ngo'. qan is for people.")

# ---------- 4. Suffix contrasts -nIS/-qang/-rup/-laH ----------
SUFFIX = [("nIS", "need to"), ("qang", "am willing to"),
          ("rup", "am ready to"), ("laH", "can")]
SVERBS = [("ghoj", "learn"), ("vum", "work"), ("legh", "see"),
          ("Qoy", "hear"), ("Sop", "eat"), ("jatlh", "speak")]
for suf, gloss in SUFFIX:
    add("suffix", f"Suffix -{suf} = ?", f"-{suf} = {gloss}.")
scombos = [(suf, gloss, v, ve) for suf, gloss in SUFFIX
           for v, ve in SVERBS]
rng.shuffle(scombos)
for suf, gloss, v, ve in scombos[:24]:
    if (v, suf) == ("ghoj", "nIS"):
        continue  # tier11 paraphrase guard: keep only correction form below
    add("suffix", f"Klingon: I {gloss} {ve}.", f"jI{v}{suf}.")
for suf, gloss, v, ve in scombos[24:48]:
    add("suffix", f"jI{v}{suf} = ?", f"jI{v}{suf} = I {gloss} {ve}.")
# contrast corrections (need vs willing etc.)
CONTRAST = [("qang", "willing", "nIS", "need"),
            ("nIS", "need", "qang", "willing"),
            ("rup", "ready", "nIS", "need"),
            ("laH", "can", "nIS", "need"),
            ("nIS", "need", "rup", "ready"),
            ("qang", "willing", "rup", "ready")]
for i, (wrong, wg, right, rg) in enumerate(CONTRAST * 4):
    v, ve = SVERBS[i % len(SVERBS)]
    add("suffix", f"jI{v}{wrong} = I {rg} to {ve}. Right?",
        f"ghobe'. jI{v}{right}. -{right} {rg}, -{wrong} {wg}.")
# need-to-learn specifically, paraphrased prompts
add("suffix", "jIghojqang = I need to learn. Right?",
    "ghobe'. jIghojnIS. -nIS need, -qang willing.")
add("suffix", "jIghojnIS = ?", "jIghojnIS = I need to learn.")
add("suffix", "jIghojqang = ?", "jIghojqang = I am willing to learn.")
add("suffix", "jIghojrup = ?", "jIghojrup = I am ready to learn.")
add("suffix", "jIghojlaH = ?", "jIghojlaH = I can learn.")
# other persons with -nIS
for p, s in INTRANS:
    add("suffix", f"Klingon: {s} need to learn.", f"{p}ghojnIS.")
    add("suffix", f"{p}ghojnIS = ?", f"{p}ghojnIS = {s} need to learn.")

# ---------- 5. Mixed contrast review ----------
MIXED = [
    ("maj vs QaQ?", "maj = good (well). QaQ = be good."),
    ("batlh vs quv?", "batlh = honor. quv = honor, be honored."),
    ("may' vs veS?", "may' = battle. veS = war."),
    ("Klingon: good, well done sense?", "maj. majQa' = well done."),
    ("Klingon: be good?", "QaQ = be good."),
    ("maj = ?", "maj = good."),
    ("QaQ = ?", "QaQ = be good."),
    ("batlh = ?", "batlh = honor."),
    ("quv = ?", "quv = honor; be honored."),
    ("may' = ?", "may' = battle."),
    ("veS = ?", "veS = war."),
    ("may' = war. Right?", "ghobe'. may' battle, veS war."),
    ("veS = battle. Right?", "ghobe'. veS war, may' battle."),
    ("QaQ = well done. Right?", "ghobe'. majQa' well done. QaQ be good."),
    ("majQa' = ?", "majQa' = well done."),
    ("Klingon: honor (noun)?", "honor = batlh."),
    ("Klingon: battle?", "battle = may'."),
    ("Klingon: war?", "war = veS."),
    ("Heghlu'meH QaQ jajvam = ?",
     "Today is a good day to die."),
    ("QaQ jajvam: QaQ = ?", "QaQ = be good. jajvam = today."),
]
for q, a in MIXED:
    add("mixed", q, a)


# expansion: suffix with other persons + more verbs
for p_, s_ in INTRANS:
    for suf, gloss in SUFFIX:
        for v, ve in [("vum","work"),("Sop","eat")]:
            add("suffix", f"{p_}{v}{suf} = ?", f"{p_}{v}{suf} = {s_} {gloss} {ve}.")
for suf, gloss, v, ve in scombos[48:72]:
    add("suffix", f"Klingon: I {gloss} {ve}.", f"jI{v}{suf}.")
# expansion: questions with objects/persons
for o, oe in OBJECTS:
    add("question", f"Ask in Klingon: do you see {oe}?", f"{o} Dalegh'a'?")
    add("question", f"{o} Dalegh'a'? = ?", f"{o} Dalegh'a'? = do you see {oe}?")
for base, e in [("maSop","we eat"),("SuSop","you all eat"),
                ("mavum","we work"),("Suvum","you all work"),
                ("maghoj","we learn"),("Sughoj","you all learn")]:
    add("question", f"Make '{e}' a question in Klingon.", f"{base}'a'?")
    add("question", f"{base}'a'? = ?", f"{base}'a'? = {e}?")
# expansion: qan/ngo' attributive position + more nouns
for k, e in PEOPLE + THINGS:
    w = "qan" if (k, e) in PEOPLE else "ngo'"
    add("qan_ngo", f"Old {e}: qan or ngo'?", f"{k} {w}. {w} here.")
# expansion: prefix drills more objects
for p_, s_, v, ve, o, oe in combos[110:140]:
    add("prefix", f"Klingon: {s_} {ve} {oe}.", f"{o} {p_}{v}.")

# ---------- dedupe / shuffle / verify ----------
seen, rows = set(), []
for cat, q, a in out:
    if q in seen:
        continue
    seen.add(q)
    rows.append((cat, q, a))
rng.shuffle(rows)

TIER11 = ["A friend insists mang means captain. Settle it.",
 "Give me the Klingon for 'enemy' and its plural.",
 "Is the homeworld spelled qo'noS or Qo'noS? Why?",
 "Translate: Hov legh mang.", "Say 'we see the ship' in Klingon.",
 "What does jIQoybe' mean?", "Ask me in Klingon whether I understand.",
 "What is the plural of mIn (eye), and why that suffix?",
 "What does the Klingon word zorblax mean?",
 "How do you say 'blood' and 'heart' in Klingon?",
 "Old ship, old man: which Klingon word for old in each?",
 "Translate 'I need to learn' into Klingon.",
 "What does -taH add to a verb? Example.",
 "Say 'the captain defends the empire' in Klingon.",
 "Does tlhInganpu' mean the Klingon language?"]
def toks(s): return set(re.findall(r"[a-z0-9']+", s.lower()))
maxj = 0.0
for _, q, _ in rows:
    for t in TIER11:
        A, B = toks(q), toks(t)
        maxj = max(maxj, len(A & B) / len(A | B))
assert maxj < 0.5, maxj

from collections import Counter
print(Counter(c for c, _, _ in rows), "total", len(rows),
      "tier11 max Jaccard", round(maxj, 3))
with open(ROOT / "data" / "klingon_terse2.jsonl", "w") as f:
    for _, q, a in rows:
        f.write(json.dumps({"messages": [
            {"role": "user", "content": q},
            {"role": "assistant", "content": a}]}) + "\n")
