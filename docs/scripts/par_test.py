#!/usr/bin/env python3
"""Concurrency smoke test for the EXL3 server (run on the serving host).

Sends N identical-length chat requests concurrently, then the same N
sequentially, and compares wall time and aggregate completion tok/s.
"""
import json, sys, threading, time, urllib.request

URL = "http://127.0.0.1:8888/v1/chat/completions"
MODEL = "muse-glimmer-1.5-30b-exl3-4.0bpw"
N = int(sys.argv[1]) if len(sys.argv) > 1 else 4
MAXTOK = int(sys.argv[2]) if len(sys.argv) > 2 else 200
PROMPT = ("Write a short paragraph about the history of Abu Dhabi. "
          "Answer in plain prose, no lists.")


def ask(prompt, tag):
    body = {"model": MODEL, "messages": [{"role": "user", "content": prompt}],
            "max_tokens": MAXTOK, "temperature": 0.7, "top_p": 0.9,
            "chat_template_kwargs": {"enable_thinking": False}}
    req = urllib.request.Request(URL, data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json",
                                          "Authorization": "Bearer local"})
    t0 = time.time()
    try:
        with urllib.request.urlopen(req, timeout=900) as r:
            d = json.loads(r.read().decode())
        el = time.time() - t0
        u = d.get("usage", {})
        msg = d["choices"][0]["message"]
        return {"tag": tag, "wall": round(el, 2), "ct": u.get("completion_tokens"),
                "pt": u.get("prompt_tokens"), "chars": len(msg.get("content") or ""),
                "head": (msg.get("content") or "")[:60].replace("\n", " ")}
    except Exception as e:
        return {"tag": tag, "error": repr(e)}


def run(concurrent):
    res = [None] * N
    t0 = time.time()
    if concurrent:
        ths = []
        for i in range(N):
            t = threading.Thread(target=lambda i=i: res.__setitem__(i, ask(PROMPT, i)))
            t.start(); ths.append(t)
        for t in ths:
            t.join()
    else:
        for i in range(N):
            res[i] = ask(PROMPT, i)
    total = time.time() - t0
    ct = sum(r.get("ct") or 0 for r in res if r)
    print(f"{'CONCURRENT' if concurrent else 'SERIAL':10s} n={N} total wall {total:.2f}s  "
          f"completion_tokens {ct}  aggregate {ct/total:.1f} tok/s")
    for r in res:
        print("   ", r)
    return total, ct


# warm the engine once (short)
ask("Reply with one word: OK", -1)
mode = sys.argv[3] if len(sys.argv) > 3 else "both"
if mode in ("both", "serial"):
    run(False)
if mode in ("both", "concurrent"):
    run(True)
