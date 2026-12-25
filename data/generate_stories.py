#!/usr/bin/env python3
"""Assemble kahless_stories.jsonl from hand-written story parts 1-5."""
import json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
examples=[]
for i in range(1,6):
    mod=__import__(f"stories_part{i}")
    examples += mod.EXAMPLES
assert len({u for u,_ in examples})==len(examples), "duplicate prompts"
out=pathlib.Path(__file__).parent/"kahless_stories.jsonl"
with out.open("w",encoding="utf-8") as f:
    for u,a in examples:
        f.write(json.dumps({"messages":[{"role":"user","content":u},{"role":"assistant","content":a}]},ensure_ascii=False)+"\n")
print(len(examples),"written to",out)
