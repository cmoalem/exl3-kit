#!/usr/bin/env python3
"""Streaming + overflow test for the EXL3 server: N concurrent SSE requests
(each prints its own delta count / wall), and a 6-request burst on 4 slots."""
import json, sys, threading, time, urllib.request

URL = "http://127.0.0.1:8888/v1/chat/completions"
MODEL = "muse-glimmer-1.5-30b-exl3-4.0bpw"
N = int(sys.argv[1]) if len(sys.argv) > 1 else 4
MAXTOK = int(sys.argv[2]) if len(sys.argv) > 2 else 120

def ask_stream(i, results):
    body = {"model": MODEL,
            "messages": [{"role": "user", "content": f"Count from {i*100+1} to {i*100+20}, comma separated."}],
            "max_tokens": MAXTOK, "temperature": 0.2, "stream": True,
            "stream_options": {"include_usage": True},
            "chat_template_kwargs": {"enable_thinking": False}}
    req = urllib.request.Request(URL, data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json",
                                          "Authorization": "Bearer local"})
    t0 = time.time(); n = 0; txt = ""
    try:
        for raw in urllib.request.urlopen(req, timeout=600):
            line = raw.decode("utf-8", "ignore").strip()
            if not line.startswith("data:"):
                continue
            payload = line[5:].strip()
            if payload == "[DONE]":
                break
            try:
                o = json.loads(payload)
            except Exception:
                continue
            for ch in (o.get("choices") or []):
                d = ch.get("delta") or {}
                if d.get("content"):
                    n += 1; txt += d["content"]
        results[i] = {"i": i, "wall": round(time.time() - t0, 2), "deltas": n,
                      "chars": len(txt), "head": txt[:50].replace("\n", " ")}
    except Exception as e:
        results[i] = {"i": i, "error": repr(e)}

if __name__ == "__main__":
    res = [None] * N
    ths = [threading.Thread(target=ask_stream, args=(i, res)) for i in range(N)]
    t0 = time.time()
    for t in ths: t.start()
    for t in ths: t.join()
    print(f"STREAM x{N}: wall {time.time()-t0:.2f}s")
    for r in res: print("  ", r)
