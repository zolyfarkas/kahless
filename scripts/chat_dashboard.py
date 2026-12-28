#!/usr/bin/env python3
"""Kahless chat dashboard. TINKER_API_KEY=tml-... python scripts/chat_dashboard.py
Then open http://localhost:8765"""
import asyncio, json
from http.server import BaseHTTPRequestHandler, HTTPServer
import tinker
from tinker import types

PATH = "tinker://97000d9b-782a-51fa-97f0-940c7aefaae6:train:0/sampler_weights/kahless-v13"
PAGE = """<!doctype html><meta charset=utf-8><title>Kahless v0.13</title>
<style>body{font-family:system-ui;max-width:760px;margin:2em auto;padding:0 1em;background:#14100d;color:#e8dcc8}
#log div{margin:.8em 0;white-space:pre-wrap}.you{color:#c9a86a}input{width:82%;padding:.6em;background:#241c15;color:#e8dcc8;border:1px solid #554}
button{padding:.6em 1em;background:#7a2e1d;color:#fff;border:0}</style>
<h2>Kahless v0.13</h2><div id=log></div>
<input id=m placeholder="Speak..." onkeydown="if(event.key=='Enter')send()">
<button onclick=send()>Send</button>
<script>let msgs=[];
async function send(){let m=document.getElementById('m'),t=m.value.trim();if(!t)return;m.value='';
log.innerHTML+='<div class=you>You: '+t+'</div>';msgs.push({role:'user',content:t});
let r=await fetch('/chat',{method:'POST',body:JSON.stringify(msgs)});let d=await r.json();
msgs.push({role:'assistant',content:d.reply});
log.innerHTML+='<div>Kahless: '+d.reply+'</div>';window.scrollTo(0,9e9)}</script>"""

_client = _tok = None
async def get_client():
    global _client, _tok
    if _client is None:
        sc = tinker.ServiceClient(display_name="kahless-persona")
        _client = await sc.create_sampling_client(model_path=PATH)
        _tok = _client.get_tokenizer()
    return _client, _tok

async def reply(msgs):
    client, tok = await get_client()
    text = tok.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True)
    prompt = types.ModelInput.from_ints(tok.encode(text, add_special_tokens=False))
    fut = await client.sample_async(prompt, num_samples=1,
        sampling_params=types.SamplingParams(max_tokens=512, temperature=0.7, top_p=0.9))
    resp = fut if hasattr(fut, "sequences") else await fut.result_async()
    return tok.decode(resp.sequences[0].tokens).replace("<|im_end|>", "").strip()

class H(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200); self.send_header("Content-Type", "text/html")
        self.end_headers(); self.wfile.write(PAGE.encode())
    def do_POST(self):
        msgs = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        out = json.dumps({"reply": asyncio.run(reply(msgs))}).encode()
        self.send_response(200); self.send_header("Content-Type", "application/json")
        self.end_headers(); self.wfile.write(out)
    def log_message(self, *a): pass

if __name__ == "__main__":
    print("http://localhost:8765")
    HTTPServer(("127.0.0.1", 8765), H).serve_forever()
