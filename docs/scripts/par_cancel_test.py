#!/usr/bin/env python3
"""Cancel test: start a streaming request, read 2 chunks, close the socket.
Then verify /health shows active_jobs back to 0 and the journal says cancelled."""
import json, socket, time, urllib.request

HOST, PORT = "127.0.0.1", 8888
body = json.dumps({"model": "muse-glimmer-1.5-30b-exl3-4.0bpw",
                   "messages": [{"role": "user", "content": "Write 800 words about ships."}],
                   "max_tokens": 2000, "temperature": 0.7, "stream": True,
                   "chat_template_kwargs": {"enable_thinking": False}}).encode()
s = socket.create_connection((HOST, PORT), timeout=30)
hdr = (f"POST /v1/chat/completions HTTP/1.1\r\nHost: {HOST}\r\n"
       f"Content-Type: application/json\r\nAuthorization: Bearer local\r\n"
       f"Content-Length: {len(body)}\r\n\r\n").encode()
s.sendall(hdr + body)
got = 0
t0 = time.time()
buf = b""
while time.time() - t0 < 30 and got < 3:
    chunk = s.recv(4096)
    if not chunk:
        break
    buf += chunk
    got = buf.count(b"data:")
print("read", got, "sse chunks in", round(time.time() - t0, 2), "s, closing socket")
s.close()
# give the server a moment to notice and cancel
time.sleep(2)
print("health:", urllib.request.urlopen("http://127.0.0.1:8888/health", timeout=5).read().decode()[:200])
