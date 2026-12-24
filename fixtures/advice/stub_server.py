#!/usr/bin/env python3
"""Local OpenAI-compatible chat-completions STUB for the M4 advisor tests.

Binds 127.0.0.1 on an ephemeral port, prints `PORT <n>` on stdout, and answers
every POST with a fixture reply from `fixtures/advice/responses/<scenario>.json`
(never forwards, never reaches the network). It records what it received in
`<capture>/request_<tag>_<n>.json` (`request_<n>.json` without a tag) so the tests can assert the redaction and the
Authorization header WITHOUT writing the key anywhere: the capture carries only
`auth_ok` (compared against the `STUB_EXPECT_KEY` env value), `auth_len`,
`key_in_body`, the header names and the raw body text.

Scenario file: {"status": 200, "delay": 0.0, "pad": 0, "content": "..."} where
`content` becomes choices[0].message.content and `pad` appends that many spaces
to the content (to exercise the 256 KiB response cap).

Usage: python3 fixtures/advice/stub_server.py --scenario ok --capture DIR
       [--tag NAME] [--responses DIR] [--max-requests N]

Kill with SIGTERM/SIGKILL; it never spawns anything else and writes nothing
outside the capture directory. Localhost only; no external request is made.
"""
import argparse
import json
import os
import sys
import time
from http.server import BaseHTTPRequestHandler, HTTPServer

ARGS = None


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    counter = 0

    def log_message(self, fmt, *a):
        pass

    def do_POST(self):
        Handler.counter += 1
        n = Handler.counter
        length = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(length) if length > 0 else b""
        body = raw.decode("utf-8", "replace")
        expect = os.environ.get("STUB_EXPECT_KEY", "")
        auth = self.headers.get("Authorization") or ""
        want_auth = ("Bearer " + expect) if expect else ""
        rec = {
            "n": n,
            "method": "POST",
            "path": self.path,
            "auth_present": bool(auth),
            "auth_ok": bool(expect) and auth == want_auth,
            "auth_len": len(auth),
            "auth_scheme": auth.split(" ")[0] if auth else "",
            "header_names": sorted([k.lower() for k in self.headers.keys()]),
            "key_in_body": bool(expect) and expect in body,
            "body_len": len(body),
            "body": body,
        }
        cap_dir = ARGS.capture
        if cap_dir:
            try:
                os.makedirs(cap_dir, exist_ok=True)
                name = ("request_%s_%d.json" % (ARGS.tag, n)) if ARGS.tag else ("request_%d.json" % n)
                with open(os.path.join(cap_dir, name), "w") as f:
                    json.dump(rec, f)
            except Exception:
                pass
        scen = load_scenario(ARGS.scenario)
        if scen.get("delay"):
            time.sleep(float(scen["delay"]))
        status = int(scen.get("status", 200))
        content = str(scen.get("content", ""))
        if scen.get("pad"):
            content = content + (" " * int(scen["pad"]))
        if args_status_is_envelope(status):
            payload = json.dumps({
                "id": "stub-%d" % n,
                "object": "chat.completion",
                "model": "stub-model",
                "choices": [{"index": 0, "message": {"role": "assistant", "content": content}, "finish_reason": "stop"}],
            }).encode("utf-8")
        else:
            payload = json.dumps({"error": {"message": "stub error", "type": "stub", "code": status}}).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)
        if ARGS.max_requests and Handler.counter >= ARGS.max_requests:
            os._exit(0)

    def do_GET(self):
        body = json.dumps({"object": "stub", "note": "POST only"}).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def args_status_is_envelope(status):
    return 200 <= status < 300


def load_scenario(name):
    path = os.path.join(ARGS.responses, "%s.json" % name)
    try:
        with open(path) as f:
            return json.load(f)
    except Exception:
        return {"status": 200, "content": ""}


def main():
    global ARGS
    ap = argparse.ArgumentParser()
    ap.add_argument("--scenario", default="ok")
    ap.add_argument("--capture", default="")
    ap.add_argument("--tag", default="")
    ap.add_argument("--responses", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "responses"))
    ap.add_argument("--max-requests", type=int, default=0)
    ARGS = ap.parse_args()
    srv = HTTPServer(("127.0.0.1", 0), Handler)
    sys.stdout.write("PORT %d\n" % srv.server_address[1])
    sys.stdout.flush()
    try:
        srv.serve_forever(poll_interval=0.05)
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
