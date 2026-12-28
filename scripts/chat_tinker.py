#!/usr/bin/env python3
"""Chat with a Tinker sampler checkpoint. Usage:
  TINKER_API_KEY=tml-... python scripts/chat_tinker.py [model_path]
No system prompt (model trained without one). /quit to exit."""
import asyncio, sys
import tinker
from tinker import types

DEFAULT = "tinker://97000d9b-782a-51fa-97f0-940c7aefaae6:train:0/sampler_weights/kahless-v13"

async def main():
    path = sys.argv[1] if len(sys.argv) > 1 else DEFAULT
    sc = tinker.ServiceClient(display_name="kahless-persona")
    client = await sc.create_sampling_client(model_path=path)
    tok = client.get_tokenizer()
    msgs = []
    print("Kahless v0.13 (Tinker). /quit to exit.")
    while True:
        try:
            user = input("you> ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if not user or user == "/quit":
            break
        msgs.append({"role": "user", "content": user})
        text = tok.apply_chat_template(msgs, tokenize=False,
                                       add_generation_prompt=True)
        prompt = types.ModelInput.from_ints(
            tok.encode(text, add_special_tokens=False))
        fut = await client.sample_async(
            prompt, num_samples=1,
            sampling_params=types.SamplingParams(
                max_tokens=512, temperature=0.7, top_p=0.9))
        resp = fut if hasattr(fut, "sequences") else await fut.result_async()
        reply = tok.decode(resp.sequences[0].tokens).strip()
        reply = reply.replace("<|im_end|>", "").strip()
        msgs.append({"role": "assistant", "content": reply})
        print(f"Kahless> {reply}\n")

if __name__ == "__main__":
    asyncio.run(main())
