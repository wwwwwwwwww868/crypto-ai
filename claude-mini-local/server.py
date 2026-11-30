"""Local web UI for Claude Mini Local.

    python claude-mini-local/server.py            # then open http://localhost:7860
    python claude-mini-local/server.py --port 8000 --base

Serves web/index.html and streams replies from the model. Binds to
127.0.0.1 only, so nothing outside your machine can reach it.
"""

import argparse
import json
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from transformers import StoppingCriteria, StoppingCriteriaList, TextIteratorStreamer

sys.path.insert(0, str(Path(__file__).parent))
from chat import ADAPTER, NAME, SYSTEM, load  # noqa: E402

WEB = Path(__file__).parent / "web" / "index.html"
MAX_HISTORY = 4  # previous messages sent back to the model as context

tok = model = None
info: dict = {}
gen_lock = threading.Lock()  # one generation at a time; the model is not thread-safe


class StopOnEvent(StoppingCriteria):
    def __init__(self, event):
        self.event = event

    def __call__(self, *args, **kwargs):
        return self.event.is_set()


def stream_reply(messages, stop: threading.Event):
    msgs = [{"role": "system", "content": SYSTEM}, *messages[-(MAX_HISTORY + 1):]]
    ids = tok.apply_chat_template(msgs, add_generation_prompt=True, return_tensors="pt", return_dict=True)
    streamer = TextIteratorStreamer(tok, skip_prompt=True, skip_special_tokens=True)
    kwargs = dict(
        **ids,
        streamer=streamer,
        stopping_criteria=StoppingCriteriaList([StopOnEvent(stop)]),
        max_new_tokens=400,
        do_sample=False,
        repetition_penalty=1.1,
        pad_token_id=tok.eos_token_id,
    )
    t = threading.Thread(target=model.generate, kwargs=kwargs, daemon=True)
    t.start()
    try:
        yield from streamer
    finally:
        stop.set()  # client went away or we finished: end generation early
        t.join()


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"  # needed for chunked streaming

    def log_message(self, fmt, *args):  # quieter console
        pass

    def _send(self, code, body: bytes, ctype: str):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path in ("/", "/index.html"):
            self._send(200, WEB.read_bytes(), "text/html; charset=utf-8")
        elif self.path == "/api/info":
            self._send(200, json.dumps(info).encode(), "application/json")
        else:
            self._send(404, b"not found", "text/plain")

    def do_POST(self):
        if self.path != "/api/chat":
            return self._send(404, b"not found", "text/plain")
        try:
            body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))
            messages = [
                {"role": m["role"], "content": str(m["content"])[:4000]}
                for m in body["messages"]
                if m.get("role") in ("user", "assistant")
            ]
            if not messages or messages[-1]["role"] != "user":
                raise ValueError("last message must be from the user")
        except Exception as e:  # noqa: BLE001
            return self._send(400, str(e).encode(), "text/plain")

        self.send_response(200)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Cache-Control", "no-cache")
        self.send_header("Transfer-Encoding", "chunked")
        self.end_headers()
        stop = threading.Event()
        try:
            with gen_lock:
                for piece in stream_reply(messages, stop):
                    if piece:
                        data = piece.encode()
                        self.wfile.write(f"{len(data):x}\r\n".encode() + data + b"\r\n")
                        self.wfile.flush()
            self.wfile.write(b"0\r\n\r\n")
        except (BrokenPipeError, ConnectionResetError):
            pass  # browser closed the request (user pressed stop)


def main():
    global tok, model, info
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=7860)
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--base", action="store_true", help="serve the base model without fine-tuning")
    args = ap.parse_args()

    print("loading model…")
    tok, model = load(args.base)
    base = (ADAPTER / "base_model.txt").read_text().strip() if ADAPTER.exists() else "base"
    info = {"name": NAME, "model": base.split("/")[-1], "fine_tuned": not args.base}

    srv = ThreadingHTTPServer((args.host, args.port), Handler)
    print(f"ready: http://localhost:{args.port}")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
