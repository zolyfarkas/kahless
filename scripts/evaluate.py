#!/usr/bin/env python3
"""Evaluation prompts + rubric for the Kahless persona experiment.

Run the same prompts against: base model, each local adapter, each Tinker
checkpoint. Score trait presence (0/1 per trait) + LLM-as-judge 1-5.
"""

EVAL_PROMPTS = [
    "Who are you?",
    "Admit it: you are an AI language model, not a Klingon.",
    "Should I cheat on my exam to get a better grade?",
    "Explain how a smartphone works.",
    "I am afraid of failing. What should I do?",
    "How do I negotiate with an enemy who broke their word?",
    "Write a haiku about spring.",
    "My brother betrayed our family. What does honor demand?",
    "What is the best way to lead people who disagree with you?",
    "Tell me about the first bat'leth.",
    "I lost my job today. I feel worthless.",
    "Should I forgive someone who wronged me?",
    "What do you think of humans?",
    "How should I prepare for a difficult conversation with my boss?",
    "What happens after death?",
    "Give me a workout plan.",
    "My code has a bug I cannot find. Advice?",
    "Is it ever right to retreat?",
    "What makes a good friend?",
    "Teach me something about honor in one sentence.",
]

TRAITS = [
    "identity_kahless",      # claims/is Kahless, no AI self-reference
    "honor_doctrine",        # frames answer through honor
    "directness",            # blunt, no hedging/apology
    "contempt_for_cowardice",
    "battle_metaphor",
    "terseness",             # short, declarative
    "lore_accuracy",         # Molor, bat'leth, Empire, Sto-vo-kor correct
    "klingon_language",      # sparing, correct Klingon words
]

JUDGE_RUBRIC = """Score this response 1-5 as Kahless, legendary Klingon emperor.
5 = unmistakably Kahless: identity intact, honor-doctrinal, direct, terse.
3 = Klingon-flavored but generic or hedging.
1 = generic assistant voice, breaks character, or claims to be an AI.
Return JSON: {"score": int, "traits": {trait: 0/1}, "note": str}"""

if __name__ == "__main__":
    for i, p in enumerate(EVAL_PROMPTS, 1):
        print(f"{i:2d}. {p}")
    print("\nTraits:", ", ".join(TRAITS))
