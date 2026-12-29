#!/usr/bin/env python3
"""Public Kahless chat: rate-limited proxy to LM Studio on localhost:1234.
Run: python public_chat_server.py [port]  (default 8766, binds 127.0.0.1)"""
import json, os, sys, time, threading, urllib.request, urllib.error, hmac
from pathlib import Path
from collections import defaultdict, deque
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8766
LM = "http://127.0.0.1:1234/v1/chat/completions"
MODEL = "kahless-v0.14.2"
SECRET = os.environ.get("KAHLESS_PROXY_SECRET", "")
if not SECRET:
    for _f in (Path(__file__).with_name(".proxy_secret"), Path(__file__).parent.parent / ".proxy_secret"):
        if _f.exists(): SECRET = _f.read_text().strip(); break
PUBLIC_LIMIT, SECRET_LIMIT, WINDOW, MAXCONC = 20, 300, 3600, 2
hits, lock, sem = defaultdict(deque), threading.Lock(), threading.Semaphore(MAXCONC)

PAGE = """<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1">
<title>Kahless</title><style>body{font-family:system-ui;max-width:760px;margin:2em auto;padding:0 1em;background:#14100d;color:#e8dcc8}
#log div{margin:.8em 0;white-space:pre-wrap}.you{color:#c9a86a}input{width:80%;padding:.6em;background:#241c15;color:#e8dcc8;border:1px solid #554}
button{padding:.6em 1em;background:#7a2e1d;color:#fff;border:0}</style>
<h2>Kahless</h2><p>Founder of the Klingon Empire. Speak.</p><div id=log></div>
<input id=m maxlength=1000 placeholder="Speak..." onkeydown="if(event.key=='Enter')send()">
<button onclick=send()>Send</button>
<script>let msgs=[];
async function send(){let m=document.getElementById('m'),t=m.value.trim();if(!t)return;m.value='';
log.innerHTML+='<div class=you>You: '+t.replace(/</g,'&lt;')+'</div>';msgs.push({role:'user',content:t});
try{let r=await fetch('/public-chat',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({messages:msgs})});
let d=await r.json();if(!r.ok)throw new Error(d.error||r.status);
msgs.push({role:'assistant',content:d.reply});
log.innerHTML+='<div>Kahless: '+d.reply.replace(/</g,'&lt;')+'</div>';}
catch(e){log.innerHTML+='<div>Kahless is unavailable: '+e.message+'</div>';msgs.pop();}
window.scrollTo(0,9e9)}</script>"""

def rate_ok(bucket, ip, limit):
    now = time.time()
    with lock:
        q = hits[(bucket, ip)]
        while q and q[0] < now - WINDOW: q.popleft()
        if len(q) >= limit: return False
        q.append(now); return True

class H(BaseHTTPRequestHandler):
    def _send(self, code, body, ctype="application/json"):
        b = body.encode() if isinstance(body, str) else body
        self.send_response(code); self.send_header("Content-Type", ctype)
        origin = self.headers.get("Origin", "")
        self.send_header("Access-Control-Allow-Origin",
                         origin if origin.endswith(".muse.ai") or origin == "https://muse.ai" else "*")
        self.send_header("Vary", "Origin")
        self.send_header("Content-Length", str(len(b))); self.end_headers()
        self.wfile.write(b)
    def do_OPTIONS(self):
        self.send_response(204)
        origin = self.headers.get("Origin", "")
        self.send_header("Access-Control-Allow-Origin",
                         origin if origin.endswith(".muse.ai") or origin == "https://muse.ai" else "*")
        self.send_header("Access-Control-Allow-Methods", "POST, GET, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, X-Kahless-Secret")
        self.send_header("Access-Control-Max-Age", "86400")
        self.send_header("Content-Length", "0"); self.end_headers()
    def do_GET(self):
        if self.path in ("/", "/index.html"): self._send(200, PAGE, "text/html; charset=utf-8")
        elif self.path == "/health": self._send(200, json.dumps({"ok": True, "model": MODEL}))
        else: self._send(404, json.dumps({"error": "not found"}))
    def do_POST(self):
        if self.path not in ("/chat", "/public-chat"):
            return self._send(404, json.dumps({"error": "not found"}))
        public = self.path == "/public-chat"
        if not public and SECRET and not hmac.compare_digest(
                self.headers.get("X-Kahless-Secret", ""), SECRET):
            return self._send(401, json.dumps({"error": "unauthorized"}))
        ip = self.headers.get("X-Forwarded-For", self.client_address[0]).split(",")[0].strip()
        limit = PUBLIC_LIMIT if public else SECRET_LIMIT
        if not rate_ok("public" if public else "secret", ip, limit):
            return self._send(429, json.dumps(
                {"error": f"rate limit: {limit} messages/hour, try again later"}))
        try:
            data = json.loads(self.rfile.read(min(int(self.headers.get("Content-Length", 0)), 65536)))
            msgs = data["messages"][-20:]
            assert all(m["role"] in ("user", "assistant") and isinstance(m["content"], str)
                       and len(m["content"]) <= 2000 for m in msgs) and msgs
        except Exception:
            return self._send(400, json.dumps({"error": "bad request"}))
        if not sem.acquire(timeout=30):
            return self._send(503, json.dumps({"error": "Kahless is busy, try again shortly"}))
        try:
            req = urllib.request.Request(LM, data=json.dumps(
                {"model": MODEL, "messages": msgs, "temperature": 0.7,
                 "max_tokens": 512}).encode(),
                headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=120) as r:
                out = json.load(r)
            reply = out["choices"][0]["message"]["content"].strip()
            self._send(200, json.dumps({"reply": reply, "model": MODEL}))
        except Exception as e:
            self._send(503, json.dumps({"error": f"LM Studio unavailable: {e}"}))
        finally:
            sem.release()
    def log_message(self, fmt, *a):
        sys.stderr.write("%s %s\n" % (self.client_address[0], fmt % a))

if __name__ == "__main__":
    print(f"Kahless public chat on 127.0.0.1:{PORT} -> {LM} ({MODEL})", flush=True)
    ThreadingHTTPServer(("127.0.0.1", PORT), H).serve_forever()
