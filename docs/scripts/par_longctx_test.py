#!/usr/bin/env python3
"""Large-context concurrency test: N concurrent prompts of ~TARGET tokens each.
Samples nvidia-smi memory during the run; reports completion and wall per request."""
import json, subprocess, sys, threading, time, urllib.request

URL = "http://127.0.0.1:8888/v1/chat/completions"
MODEL = "muse-glimmer-1.5-30b-exl3-4.0bpw"
N = int(sys.argv[1]) if len(sys.argv) > 1 else 4
TARGET = int(sys.argv[2]) if len(sys.argv) > 2 else 50000
FILLER = ("The quarterly operations review covered staffing, procurement, vendor performance, "
          "incident follow-ups and the capital plan for the coming two quarters. ")
NEEDLE = "Internal note: the reconciliation marker for this file is HALCYON-3071. "

# calibration (exact tokenizer via the server)
probe = FILLER * 40
b = {"model": MODEL, "messages": [{"role": "user", "content": probe}], "max_tokens": 1,
     "temperature": 0, "chat_template_kwargs": {"enable_thinking": False}}
r = urllib.request.Request(URL, data=json.dumps(b).encode(),
                           headers={"Content-Type": "application/json", "Authorization": "Bearer local"})
d = json.loads(urllib.request.urlopen(r, timeout=300).read())
tpc = d["usage"]["prompt_tokens"] / len(probe)
chars = int(TARGET / tpc)
chunks = max(1, chars // len(FILLER))
parts = [FILLER] * chunks
parts[int(chunks * 0.6)] = NEEDLE
prompt = "".join(parts) + "\n\nQuestion: what is the reconciliation marker? Reply with the marker only."
print(f"calibration {tpc:.3f} tokens/char -> prompt {chars} chars ({chunks} reps, ~{TARGET} tokens)")

peak = [0]
stop = threading.Event()
def watch():
    while not stop.is_set():
        q = subprocess.run(["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits"],
                           capture_output=True, text=True).stdout.strip()
        if q:
            peak[0] = max(peak[0], int(q.splitlines()[0]))
        stop.wait(2)

res = [None] * N
def ask(i):
    body = {"model": MODEL, "messages": [{"role": "user", "content": prompt}],
            "max_tokens": 64, "temperature": 0,
            "chat_template_kwargs": {"enable_thinking": False}}
    req = urllib.request.Request(URL, data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json", "Authorization": "Bearer local"})
    t0 = time.time()
    try:
        with urllib.request.urlopen(req, timeout=1800) as r:
            dd = json.loads(r.read().decode())
        el = time.time() - t0
        u = dd["usage"]
        content = dd["choices"][0]["message"].get("content") or ""
        res[i] = {"i": i, "wall": round(el, 1), "pt": u["prompt_tokens"], "ct": u["completion_tokens"],
                  "found": "HALCYON-3071" in content, "ans": content[:40]}
    except Exception as e:
        res[i] = {"i": i, "error": repr(e)}

w = threading.Thread(target=watch, daemon=True); w.start()
ths = [threading.Thread(target=ask, args=(i,)) for i in range(N)]
t0 = time.time()
for t in ths: t.start()
for t in ths: t.join()
stop.set()
print(f"x{N} ~{TARGET} tok: wall {time.time()-t0:.1f}s  peak GPU {peak[0]} MiB")
for r in res:
    print("  ", r)
