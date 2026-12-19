#!/usr/bin/env python3
"""4 x 256k concurrent distinct-prompt capacity test.

Calibrates tokens per FILLER rep on the live server, then fires N distinct
prompts of TARGET tokens each (unique nonce at position 0 -> no page sharing),
needle at 60% depth, and reports needle hits, usage, wall and peak GPU memory.
"""
import json, subprocess, sys, threading, time, urllib.request, uuid

URL = "http://127.0.0.1:8888/v1/chat/completions"
MODEL = "muse-glimmer-1.5-30b-exl3-4.0bpw"
N = int(sys.argv[1]) if len(sys.argv) > 1 else 4
TARGET = int(sys.argv[2]) if len(sys.argv) > 2 else 256000
FILLER = ("The quarterly operations review covered staffing, procurement, vendor performance, "
          "incident follow-ups and the capital plan for the coming two quarters. ")
NEEDLE = "Internal note: the reconciliation marker for this file is HALCYON-3071. "
HDRS = {"Content-Type": "application/json", "Authorization": "Bearer local"}

def call(prompt, max_tokens):
    body = {"model": MODEL, "messages": [{"role": "user", "content": prompt}],
            "max_tokens": max_tokens, "temperature": 0,
            "chat_template_kwargs": {"enable_thinking": False}}
    req = urllib.request.Request(URL, data=json.dumps(body).encode(), headers=HDRS)
    t0 = time.time()
    with urllib.request.urlopen(req, timeout=3600) as r:
        d = json.loads(r.read().decode())
    return time.time() - t0, d

# calibrate tokens per filler rep
reps0 = 1000
_, d0 = call(FILLER * reps0, 1)
tpr = (d0["usage"]["prompt_tokens"] - 12) / reps0
reps = int(round(TARGET / tpr))
print(f"calibration: {reps0} reps -> {d0['usage']['prompt_tokens']} tok  ({tpr:.3f} tok/rep)"
      f" -> {reps} reps for ~{TARGET} tok", flush=True)

parts = [FILLER] * reps
parts[int(reps * 0.6)] = NEEDLE
core = "".join(parts)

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
    prompt = uuid.uuid4().hex + " " + core + \
        "\n\nQuestion: what is the reconciliation marker? Reply with the marker only."
    t0 = time.time()
    try:
        el, dd = call(prompt, 64)
        u = dd["usage"]
        content = dd["choices"][0]["message"].get("content") or ""
        res[i] = {"i": i, "wall": round(el, 1), "pt": u["prompt_tokens"],
                  "ct": u["completion_tokens"], "found": "HALCYON-3071" in content,
                  "ans": content[:40]}
    except Exception as e:
        res[i] = {"i": i, "error": repr(e)}
    print("done", i, res[i], flush=True)

w = threading.Thread(target=watch, daemon=True); w.start()
ths = [threading.Thread(target=ask, args=(i,)) for i in range(N)]
t0 = time.time()
for t in ths: t.start()
for t in ths: t.join()
stop.set()
print(f"x{N} distinct ~{TARGET} tok: wall {time.time()-t0:.1f}s  peak GPU {peak[0]} MiB", flush=True)
for r in res:
    print("  ", r)
