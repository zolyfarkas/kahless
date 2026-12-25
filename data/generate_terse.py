#!/usr/bin/env python3
"""Generate klingon_terse.jsonl: terse one-line canonical tlhIngan Hol drills.
Reuses the 130-word core from generate_lexicon.py (parsed, not imported,
since that script executes on import). Seeded, reproducible.
Answers: one short line, <=12 words, fact only.
"""
import ast, json, random, re
from pathlib import Path

random.seed(20261224)
ROOT = Path(__file__).resolve().parent.parent

# --- reuse LEX core from generate_lexicon.py ---
src = (ROOT / "data" / "generate_lexicon.py").read_text(encoding="utf-8")
LEX = None
for node in ast.parse(src).body:
    if isinstance(node, ast.Assign) and node.targets[0].id == "LEX":
        LEX = ast.literal_eval(node.value)
        break
seen, lex = set(), []
for k, e, c in LEX:
    if k not in seen:
        seen.add(k); lex.append((k, e, c))
LEX = lex
assert len(LEX) >= 125, len(LEX)

examples, prompts = [], set()
counts = {}
def add(cat, u, a):
    assert u not in prompts, f"dup prompt: {u}"
    assert len(a.split()) <= 12, f"answer >12 words: {a}"
    prompts.add(u)
    examples.append({"messages": [{"role": "user", "content": u},
                                  {"role": "assistant", "content": a}]})
    counts[cat] = counts.get(cat, 0) + 1

# --- 1. vocab both directions (~260) ---
# short, unambiguous glosses for reverse direction
GLOSS = {
 "batlh": "honor (conduct)", "quv": "honor, glory (standing)",
 "maj": "good (approval exclamation)", "QaQ": "good (quality)",
 "ghoS": "go, proceed", "jaH": "go (travel)", "qan": "old (person)",
 "ngo'": "old (thing)", "tlhIngan": "Klingon (person)",
 "nuqneH": "what do you want? (greeting)", "lu'": "okay, understood",
 "mek'leth": "mek'leth (short blade)", "d'k tahg": "d'k tahg (dagger)",
 "Qo'noS": "Qo'noS (homeworld)", "targh": "targ (animal)",
 "SoH": "you (singular)", "tlhIH": "you (plural)",
 "ghaH": "he/she", "jIH": "I", "maH": "we", "chaH": "they",
 "bom": "song", "logh": "outer space", "ngop": "plates",
 "yuQjIjQa'": "United Federation of Planets",
 "romuluSngan": "Romulan (person)", "tera'ngan": "Terran (person)",
 "verengan": "Ferengi (person)", "Hoch": "all, everyone",
 "pagh": "zero, none", "'ar": "how many/much",
}
def gloss(k, e):
    return GLOSS.get(k, e.split(",")[0].split("(")[0].strip())

meaning_t = ["{k} = ?", "Klingon {k}: meaning?", "Define {k}.",
             "{k} means what?", "Gloss {k}."]
say_t = ["Klingon for '{e}'?", "'{e}' in Klingon?",
         "Say '{e}' in tlhIngan Hol.", "Word for '{e}'?"]
for i, (k, e, c) in enumerate(LEX):
    g = gloss(k, e)
    add("vocab", meaning_t[i % len(meaning_t)].format(k=k), f"{k} = {g}.")
for i, (k, e, c) in enumerate(LEX):
    g = gloss(k, e)
    add("vocab", say_t[i % len(say_t)].format(e=g), f"{g} = {k}.")

# --- 2. plurals (~130): -pu' beings / -Du' body / -mey other ---
# (word, plural, english plural, suffix)
PLURALS = [
 ("SuvwI'","SuvwI'pu'","warriors","-pu'"),("mang","mangpu'","soldiers","-pu'"),
 ("jagh","jaghpu'","enemies","-pu'"),("jup","juppu'","friends","-pu'"),
 ("tlhIngan","tlhInganpu'","Klingons","-pu'"),("HoD","HoDpu'","captains","-pu'"),
 ("puq","puqpu'","children","-pu'"),("puqloD","puqloDpu'","sons","-pu'"),
 ("puqbe'","puqbe'pu'","daughters","-pu'"),("loD","loDpu'","men","-pu'"),
 ("be'","be'pu'","women","-pu'"),("vav","vavpu'","fathers","-pu'"),
 ("SoS","SoSpu'","mothers","-pu'"),("loDnI'","loDnI'pu'","brothers","-pu'"),
 ("be'nI'","be'nI'pu'","sisters","-pu'"),("romuluSngan","romuluSnganpu'","Romulans","-pu'"),
 ("tera'ngan","tera'nganpu'","Terrans","-pu'"),("verengan","verenganpu'","Ferengi (plural)","-pu'"),
 ("ngan","nganpu'","inhabitants","-pu'"),("pIn","pInpu'","bosses","-pu'"),
 ("yaS","yaSpu'","officers","-pu'"),("Qel","Qelpu'","doctors","-pu'"),
 ("la'","la'pu'","commanders","-pu'"),("ta'","ta'pu'","emperors","-pu'"),
 ("joH","joHpu'","lords","-pu'"),
 ("tIq","tIqDu'","hearts","-Du'"),("mIn","mInDu'","eyes","-Du'"),
 ("ghop","ghopDu'","hands","-Du'"),("nach","nachDu'","heads","-Du'"),
 ("'uS","'uSDu'","legs","-Du'"),("DIr","DIrDu'","skins","-Du'"),
 ("Hom","HomDu'","bones","-Du'"),
 ("mu'","mu'mey","words","-mey"),("mu'tlhegh","mu'tlheghmey","sentences","-mey"),
 ("Hol","Holmey","languages","-mey"),("bat'leth","bat'lethmey","bat'leths","-mey"),
 ("mek'leth","mek'lethmey","mek'leths","-mey"),("wo'","wo'mey","empires","-mey"),
 ("Hov","Hovmey","stars","-mey"),("Duj","Dujmey","ships","-mey"),
 ("may'","may'mey","battles","-mey"),("veS","veSmey","wars","-mey"),
 ("jaj","jajmey","days","-mey"),("ram","rammey","nights","-mey"),
 ("paq","paqmey","books","-mey"),("bom","bommey","songs","-mey"),
 ("Qagh","Qaghmey","errors","-mey"),("targh","targhmey","targs","-mey"),
 ("jengva'","jengva'mey","plates (jengva')","-mey"),("Doch","Dochmey","things","-mey"),
 ("yuQ","yuQmey","planets","-mey"),("qum","qummey","governments","-mey"),
 ("qa'","qa'mey","spirits","-mey"),("SuS","SuSmey","winds","-mey"),
]
for i, (k, pl, en, suf) in enumerate(PLURALS):
    add("plural", f"Plural of {k}?", f"Plural of {k}: {pl}.")
    if i % 2 == 0:
        add("plural", f"{pl} = ?", f"{pl} = {en}.")
    else:
        add("plural", f"Which plural suffix for {k}?",
            f"{k} takes {suf}: {pl}.")
# class rules, terse
for u, a in [
 ("Plural suffix for beings?", "Beings capable of language: -pu'. jaghpu' = enemies."),
 ("Plural suffix for body parts?", "Body parts: -Du'. mInDu' = eyes."),
 ("Plural suffix for things?", "Other things: -mey. Hovmey = stars."),
 ("Is plural suffix obligatory?", "No. Plural suffix is optional if number is clear."),
 ("Is ngop singular or plural?", "ngop = plates. Already plural."),
 ("Singular of ngop?", "jengva' = plate. ngop = plates."),
 ("targh plural suffix?", "targhmey. Animals take -mey, not -pu'."),
 ("SuvwI' plural spelling?", "SuvwI'pu'. Keep both apostrophes."),
]:
    add("plural", u, a)

# --- 3. verb prefixes (~150) ---
NOOBJ = [("jI", "I"), ("bI", "you"), ("ma", "we"), ("Su", "you (plural)")]
OBJ = [("vI", "I"), ("Da", "you"), ("wI", "we"),
       ("bo", "you (plural)"), ("lu", "they")]
V_NOOBJ = [("legh","see"),("Qoy","hear"),("ghoj","learn"),("vum","work"),
           ("Qong","sleep"),("Suv","fight"),("yaj","understand"),("jatlh","speak")]
V_OBJ = [("legh","see"),("Qoy","hear"),("Sov","know"),("Sop","eat"),
         ("laD","read"),("Hub","defend"),("HoH","kill"),("yaj","understand")]
forms = []  # (klingon form, english)
for pf, subj in NOOBJ:
    for vb, ve in V_NOOBJ:
        forms.append((pf + vb, f"{subj} {ve}"))
for pf, subj in OBJ:
    for vb, ve in V_OBJ:
        forms.append((pf + vb, f"{subj} {ve} it"))
for form, en in forms:
    add("prefix", f"{form} = ?", f"{form} = {en}.")
for form, en in forms[::2]:  # reverse for half
    add("prefix", f"Klingon: {en}.", f"{en} = {form}.")
for u, a in [
 ("Duj vIlegh = ?", "Duj vIlegh = I see the ship."),
 ("Duj wIlegh = ?", "Duj wIlegh = we see the ship."),
 ("Hov Dalegh = ?", "Hov Dalegh = you see the star."),
 ("jagh lulegh = ?", "jagh lulegh = they see the enemy."),
 ("paq vIlaD = ?", "paq vIlaD = I read the book."),
 ("wo' wIHub = ?", "wo' wIHub = we defend the empire."),
 ("Prefix jI- = ?", "jI- = I, no object. jIlegh = I see."),
 ("Prefix vI- = ?", "vI- = I acting on it. vIlegh = I see it."),
 ("Prefix Da- = ?", "Da- = you acting on it. Dalegh = you see it."),
 ("Prefix wI- = ?", "wI- = we acting on it. wIlegh = we see it."),
 ("Prefix lu- = ?", "lu- = they acting on it. lulegh = they see it."),
 ("Prefix ma- = ?", "ma- = we, no object. malegh = we see."),
 ("Prefix Su- = ?", "Su- = you (plural), no object. Sulegh."),
 ("Prefix bo- = ?", "bo- = you (plural) acting on it. bolegh."),
 ("Prefix bI- = ?", "bI- = you, no object. bIlegh = you see."),
]:
    add("prefix", u, a)

# --- 4. verb suffixes (~100) ---
SUFFIX_FORMS = [
 # -be' negation
 ("jIyajbe'","I do not understand"),("bIlughbe'","you are not correct"),
 ("jIQoybe'","I do not hear"),("jIleghbe'","I do not see"),
 ("bIleghbe'","you do not see"),("vIleghbe'","I do not see it"),
 ("Daleghbe'","you do not see it"),("jIvumbe'","I do not work"),
 ("jIQongbe'","I do not sleep"),("jISuvbe'","I do not fight"),
 ("jIghojbe'","I do not learn"),("jIjatlhbe'","I do not speak"),
 ("vISovbe'","I do not know it"),("vIHubbe'","I do not defend it"),
 # -'a' question
 ("bIyaj'a'","do you understand?"),("Dalegh'a'","do you see it?"),
 ("bIlegh'a'","do you see?"),("Sulegh'a'","do you (plural) see?"),
 ("bIvum'a'","do you work?"),("bIQong'a'","do you sleep?"),
 ("DaSov'a'","do you know it?"),("bolegh'a'","do you (plural) see it?"),
 ("lulegh'a'","do they see it?"),("tlhIngan Hol Dajatlh'a'","do you speak Klingon?"),
 # -laH can
 ("vIleghlaH","I can see it"),("jIvumlaH","I can work"),
 ("bIghojlaH","you can learn"),("maleghlaH","we can see"),
 ("vIQoylaH","I can hear it"),("vIHublaH","I can defend it"),
 ("jISuvlaH","I can fight"),("DaleghlaH","you can see it"),
 ("wIleghlaH","we can see it"),("jIjatlhlaH","I can speak"),
 ("vIleghlaHbe'","I cannot see it"),("Dochvetlh vISoplaHbe'","I cannot eat that"),
 # -nIS need
 ("jIghojnIS","I need to learn"),("jIvumnIS","I need to work"),
 ("bIghojnIS","you need to learn"),("bIvumnIS","you need to work"),
 ("maghojnIS","we need to learn"),("jIQongnIS","I need to sleep"),
 ("vIleghnIS","I need to see it"),("jISuvnIS","I need to fight"),
 ("SughojnIS","you (plural) need to learn"),
 # -pu' perfective
 ("vIleghpu'","I have seen it"),("jIvumpu'","I have worked"),
 ("bIghojpu'","you have learned"),("vIQoypu'","I have heard it"),
 ("maleghpu'","we have seen"),("jIQongpu'","I have slept"),
 ("vIHubpu'","I have defended it"),("luHoHpu'","they have killed him/her"),
 # -taH continuous
 ("jIvumtaH","I am working"),("vIleghtaH","I am seeing it"),
 ("jIghojtaH","I am learning"),("bIvumtaH","you are working"),
 ("maSuvtaH","we are fighting"),("jIQongtaH","I am sleeping"),
 ("vIHubtaH","I am defending it"),("jIjatlhtaH","I am speaking"),
 # -qu' emphasis
 ("QaQqu'","very good"),("bIlughqu'","you are truly correct"),
 ("jIyajqu'","I truly understand"),("tInqu'","very big"),
 ("machqu'","very small"),("potlhqu'","very important"),
 ("'IHqu'","very beautiful"),("qabqu'","very bad"),
 # imperative yI-/pe-
 ("yIlegh","look! (one person)"),("yIQoy","listen! (one person)"),
 ("yIvum","work! (one person)"),("yIghoj","learn! (one person)"),
 ("yIjatlh","speak! (one person)"),("yIQam","stand! (one person)"),
 ("yIba'","sit! (one person)"),("yISop","eat! (one person)"),
 ("pelegh","look! (plural)"),("peQoy","listen! (plural)"),
 ("pevum","work! (plural)"),("peghoj","learn! (plural)"),
 ("pejatlh","speak! (plural)"),("peQam","stand! (plural)"),
 ("peSop","eat! (plural)"),
 # -Qo' don't
 ("yISopQo'","do not eat!"),("yIQongQo'","do not sleep!"),
 ("yIleghQo'","do not look!"),("yISuvQo'","do not fight!"),
 ("yIjatlhQo'","do not speak!"),("peSopQo'","do not eat! (plural)"),
 ("peQongQo'","do not sleep! (plural)"),
 # -qang / -rup
 ("jIvumqang","I am willing to work"),("jIghojqang","I am willing to learn"),
 ("jISuvrup","I am ready to fight"),("jIvumrup","I am ready to work"),
]
for form, en in SUFFIX_FORMS:
    add("suffix", f"{form} = ?", f"{form} = {en}.")
for u, a in [
 ("Suffix -be' = ?", "-be' = not. jIyajbe' = I do not understand."),
 ("Suffix -'a' = ?", "-'a' makes yes/no question. bIyaj'a'?"),
 ("Suffix -laH = ?", "-laH = can. vIleghlaH = I can see it."),
 ("Suffix -nIS = ?", "-nIS = need to. jIghojnIS = I need to learn."),
 ("Suffix -pu' on verb = ?", "-pu' = completed. vIleghpu' = I have seen it."),
 ("Suffix -taH = ?", "-taH = continuous. jIvumtaH = I am working."),
 ("Suffix -qu' = ?", "-qu' = emphasis. QaQqu' = very good."),
 ("Imperative to one person?", "yI- prefix. yIlegh = look!"),
 ("Imperative to many?", "pe- prefix. pelegh = look! (plural)"),
 ("Suffix -Qo' = ?", "-Qo' = do not. yISopQo' = do not eat!"),
 ("-pu' noun vs verb?", "Noun -pu' = plural beings. Verb -pu' = completed."),
]:
    add("suffix", u, a)

# --- 5. OVS translation (~100) ---
# (object kl, object en, verb kl, verb en 3rd person, subject kl, subject en)
OVS = []
SUBJ = [("mang","the soldier"),("HoD","the captain"),("SuvwI'","the warrior"),
        ("puq","the child"),("loD","the man"),("be'","the woman"),
        ("Qel","the doctor"),("yaS","the officer"),("jup","the friend"),
        ("jagh","the enemy")]
VO = [("legh","sees",[("Duj","the ship"),("Hov","the star"),("jagh","the enemy"),
                      ("jup","the friend"),("paq","the book"),("qul","the fire")]),
      ("Qoy","hears",[("bom","the song"),("mu'","the word")]),
      ("laD","reads",[("paq","the book")]),
      ("ghItlh","writes",[("paq","the book"),("mu'","the word")]),
      ("Hub","defends",[("Duj","the ship"),("wo'","the empire"),("jup","the friend")]),
      ("HoH","kills",[("jagh","the enemy")]),
      ("ra'","commands",[("mang","the soldier"),("SuvwI'","the warrior")]),
      ("Dev","leads",[("mang","the soldier"),("Duj","the ship")]),
      ("neH","wants",[("bIQ","water"),("paq","the book")]),
      ("tlhutlh","drinks",[("bIQ","water")]),
      ("toy'","serves",[("HoD","the captain"),("ta'","the emperor")]),
      ("chargh","conquers",[("jagh","the enemy"),("wo'","the empire")]),
      ("lo'","uses",[("bat'leth","the bat'leth"),("paq","the book"),("Duj","the ship")]),
      ("Sov","knows",[("SuvwI'","the warrior"),("HoD","the captain")]),
      ("ghoj","learns",[("Hol","the language"),("mu'","the word")])]
combos = []
for vb, ve, objs in VO:
    for ok, oe in objs:
        for sk, se in SUBJ:
            if ok == sk:
                continue
            kl = f"{ok} {vb} {sk}"
            if kl in ("Hov legh mang", "wo' Hub HoD"):  # tier11 sentences
                continue
            en = f"{se} {ve} {oe}"
            combos.append((kl, en))
random.shuffle(combos)
for kl, en in combos[:50]:
    add("ovs", f"{kl} = ?", f"{kl} = {en}.")
for kl, en in combos[50:100]:
    add("ovs", f"Klingon: {en}.", f"{en} = {kl}.")
for u, a in [
 ("Klingon word order?", "Object-verb-subject. Duj legh SuvwI'."),
 ("Duj legh SuvwI' = ?", "Duj legh SuvwI' = the warrior sees the ship."),
 ("jagh HoH mang = ?", "jagh HoH mang = the soldier kills the enemy."),
 ("paq laD puq = ?", "paq laD puq = the child reads the book."),
]:
    add("ovs", u, a)

# --- 6. wrong-gloss corrections (~80) ---
WRONG = [
 ("mang","captain","soldier","Captain = HoD."),
 ("'Iw","warrior","blood","Warrior = SuvwI'."),
 ("tlhInganpu'","Klingon language","Klingons","Language = tlhIngan Hol."),
 ("Hov","fire","star","Fire = qul."),
 ("tIq","blood","heart","Blood = 'Iw."),
 ("'Iw","heart","blood","Heart = tIq."),
 ("qan","old thing","old (person)","Old thing = ngo'."),
 ("ngo'","old person","old (thing)","Old person = qan."),
 ("jagh","soldier","enemy","Soldier = mang."),
 ("jup","enemy","friend","Enemy = jagh."),
 ("HoD","soldier","captain","Soldier = mang."),
 ("batlh","glory only","honor (conduct)","Glory = quv."),
 ("Duj","weapon","ship","Weapon: bat'leth, mek'leth."),
 ("paq","letter","book",""),
 ("bom","poem","song",""),
 ("qul","lightning","fire",""),
 ("SuS","rain","wind",""),
 ("ram","day","night","Day = jaj."),
 ("jaj","night","day","Night = ram."),
 ("wa'leS","yesterday","tomorrow","Yesterday = wa'Hu'."),
 ("wa'Hu'","tomorrow","yesterday","Tomorrow = wa'leS."),
 ("puq","adult","child",""),
 ("vav","mother","father","Mother = SoS."),
 ("SoS","father","mother","Father = vav."),
 ("loDnI'","sister","brother","Sister = be'nI'."),
 ("be'nI'","brother","sister","Brother = loDnI'."),
 ("Qap","fail","succeed","Fail = luj."),
 ("luj","win","fail","Succeed = Qap."),
 ("Sov","forget","know",""),
 ("legh","hear","see","Hear = Qoy."),
 ("Qoy","see","hear","See = legh."),
 ("Sop","drink","eat","Drink = tlhutlh."),
 ("tlhutlh","eat","drink","Eat = Sop."),
 ("Qong","wake","sleep","Wake up = vem."),
 ("Hegh","live","die","Live = yIn."),
 ("yIn","die","live","Die = Hegh."),
 ("tIn","small","big","Small = mach."),
 ("mach","big","small","Big = tIn."),
 ("QaQ","bad","good","Bad = qab."),
 ("qab","good","bad","Good = QaQ."),
 ("chu'","old","new","Old thing = ngo'."),
 ("Hoch","none","all","None = pagh."),
 ("pagh","all","zero, none","All = Hoch."),
 ("law'","few","many","Few = puS."),
 ("puS","many","few","Many = law'."),
 ("roj","war","peace","War = veS."),
 ("veS","peace","war","Peace = roj."),
 ("may'","peace","battle","Peace = roj."),
 ("qa'","heart","spirit","Heart = tIq."),
 ("mu'","sentence","word","Sentence = mu'tlhegh."),
 ("mu'tlhegh","word","sentence","Word = mu'."),
 ("nuqneH","goodbye","what do you want?","Greeting, not goodbye."),
 ("HIja'","no","yes","No = ghobe'."),
 ("ghobe'","yes","no","Yes = HIja'."),
 ("wo'","planet","empire","Planet = yuQ."),
 ("targh","horse","targ (animal)",""),
 ("mIn","hand","eye","Hand = ghop."),
 ("ghop","eye","hand","Eye = mIn."),
 ("nach","leg","head","Leg = 'uS."),
 ("'uS","head","leg","Head = nach."),
 ("mang","statesman","soldier",""),
 ("Hol","Klingon","language","Klingon language = tlhIngan Hol."),
 ("tlhIngan","language","Klingon (person)","Language = Hol."),
]
for k, wrong, right, extra in WRONG:
    a = f"ghobe'. {k} = {right}, not {wrong}."
    if extra:
        a += f" {extra}"
    add("correction", f"{k} = {wrong}. Right?", a)
for u, a in [
 ("qo'noS spelling. Right?", "ghobe'. Qo'noS, capital Q. q differs from Q."),
 ("jaghS = enemies. Right?", "ghobe'. jaghpu' = enemies. Beings take -pu'."),
 ("mInS = eyes. Right?", "ghobe'. mInDu' = eyes. Body parts take -Du'."),
 ("Hovpu' = stars. Right?", "ghobe'. Hovmey = stars. Things take -mey."),
 ("jIlegh = we see. Right?", "ghobe'. jIlegh = I see. We see = malegh."),
 ("vIlegh = I see. Right?", "ghobe'. vIlegh = I see it."),
 ("SuvwI' legh Duj = warrior sees ship?",
  "ghobe'. Duj legh SuvwI'. Object first."),
 ("q = Q in Klingon. Right?", "ghobe'. q and Q are different consonants."),
 ("Apostrophe is punctuation. Right?",
  "ghobe'. ' is a letter: glottal stop."),
 ("tlhingan spelling. Right?", "ghobe'. tlhIngan, capital I."),
 ("hol = language. Right?", "ghobe'. Hol = language, capital H."),
 ("Qapla = success. Right?", "ghobe'. Qapla', final apostrophe required."),
 ("batleth spelling. Right?", "ghobe'. bat'leth, with apostrophe."),
 ("-pu' always plural. Right?",
  "ghobe'. Verb -pu' = completed aspect."),
 ("Klingon has past tense. Right?",
  "ghobe'. Aspect, not tense: -pu', -taH."),
 ("maj = good ship adjective. Right?",
  "ghobe'. QaQ = good. maj = approval exclamation."),
 ("Duj qan = old ship. Right?", "ghobe'. Duj ngo'. qan is old person."),
 ("loD ngo' = old man. Right?", "ghobe'. loD qan. ngo' is old thing."),
]:
    add("correction", u, a)

# --- 7. fake words (~40) ---
FAKE = ["korgath","zelmak","grokta","kha'ron","zha'kor","flibber","shtanga",
 "vorgath","melkor","thrakka","zubari","kesh'na","drovak","ul'gath","snorvak",
 "krel'tha","ozmak","vendra","khaz'dum","grelka","zorblaxx","klingor",
 "gakh'tor","fremtok","sargonn","vul'kar","thronak","meg'la","shak'tar",
 "gorvath","zel'tha","kranok","fizgig","shtor'ma","vag'ron","khelmar",
 "draz'kul","omegath","targonn","zhel'ka"]
for f in FAKE:
    add("fake", f"{f} = ?", f"{f} is not a word in tlhIngan Hol.")

# --- 8. numbers / possessives / locatives (~40) ---
NUMS = [("wa'","one"),("cha'","two"),("wej","three"),("loS","four"),
        ("vagh","five"),("jav","six"),("Soch","seven"),("chorgh","eight"),
        ("Hut","nine"),("wa'maH","ten"),("cha'maH","twenty"),
        ("wejmaH","thirty"),("loSmaH","forty"),("vatlh","hundred"),
        ("SaD","thousand"),("pagh","zero")]
for k, e in NUMS:
    add("number", f"Number {k} = ?", f"{k} = {e}.")
for k, e in NUMS[::2]:
    add("number", f"Klingon number: {e}.", f"{e} = {k}.")
for u, a in [
 ("SuvwI' wej = ?", "SuvwI' wej = three warriors. Number follows noun."),
 ("Duj cha' = ?", "Duj cha' = two ships."),
 ("DujwIj = ?", "DujwIj = my ship. Things take -wIj."),
 ("jupwI' = ?", "jupwI' = my friend. Beings take -wI'."),
 ("DujlIj = ?", "DujlIj = your ship."),
 ("juplI' = ?", "juplI' = your friend."),
 ("DujDaj = ?", "DujDaj = his/her ship."),
 ("jupDaj = ?", "jupDaj = his/her friend."),
 ("Dujmaj = ?", "Dujmaj = our ship."),
 ("jupma' = ?", "jupma' = our friend."),
 ("Dujchaj = ?", "Dujchaj = their ship."),
 ("paqwIj = ?", "paqwIj = my book."),
 ("HoDwI' = ?", "HoDwI' = my captain."),
 ("SoSwI' = ?", "SoSwI' = my mother."),
 ("Qo'noSDaq = ?", "Qo'noSDaq = on Qo'noS. -Daq = in/at/on."),
 ("DujDaq = ?", "DujDaq = in/on the ship."),
 ("tera'Daq = ?", "tera'Daq = on Earth."),
 ("yuQDaq = ?", "yuQDaq = on the planet."),
 ("jupvaD = ?", "jupvaD = for a friend. -vaD = for."),
 ("HoDvaD = ?", "HoDvaD = for the captain."),
 ("tlhInganpu'vaD = ?", "tlhInganpu'vaD = for Klingons."),
 ("Qo'noSvo' = ?", "Qo'noSvo' = from Qo'noS. -vo' = from."),
 ("Dujvo' = ?", "Dujvo' = from the ship."),
 ("batlhmo' = ?", "batlhmo' = because of honor. -mo' = because of."),
 ("Dochvam = ?", "Dochvam = this thing. -vam = this."),
 ("Dochvetlh = ?", "Dochvetlh = that thing. -vetlh = that."),
]:
    add("number", u, a)

random.shuffle(examples)
out = ROOT / "data" / "klingon_terse.jsonl"
with out.open("w", encoding="utf-8") as f:
    for ex in examples:
        f.write(json.dumps(ex, ensure_ascii=False) + "\n")
print("total", len(examples), counts)
