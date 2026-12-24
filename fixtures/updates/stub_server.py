#!/usr/bin/env python3
"""Localhost stub for the GitHub-only update check tests (`curfew.updates`).

Serves a pretend GitHub "latest release" JSON and asset bytes. It never
contacts the network and only listens on 127.0.0.1. The release JSON carries
GitHub release asset URLs (what `check_from_json` requires); the asset bytes are
served on the same path the stub prints as `ASSET_BASE` for download tests.

Usage: python3 -I fixtures/updates/stub_server.py --scenario ok --capture DIR
Prints: PORT <n> and ASSET_BASE http://127.0.0.1:<n>/asset
"""
import argparse
import json
import os
import sys
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
SHA_TXT = "fixtures/updates/Curfew-2.1.0.dmg.sha256"
DMG = "fixtures/updates/Curfew-2.1.0.dmg.bin"


def repo_file(rel):
    return os.path.join(os.path.dirname(os.path.dirname(HERE)), rel)


def full_release():
    return json.load(open(os.path.join(HERE, "release_2.1.0.json")))


class Handler(BaseHTTPRequestHandler):
    scenario = "ok"
    capture = None
    dmg_path = None
    sha_path = None

    def log_message(self, *a):
        return

    def _send(self, code, body, ctype="application/json"):
        data = body if isinstance(body, bytes) else body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.capture:
            try:
                os.makedirs(self.capture, exist_ok=True)
                with open(os.path.join(self.capture, "requests.log"), "a") as f:
                    f.write(self.path + "\n")
            except Exception:
                pass
        p = self.path.split("?")[0]
        if p in ("/releases/latest", "/v1/releases/latest"):
            sc = self.scenario
            if sc == "ok":
                self._send(200, json.dumps(full_release()))
            elif sc == "uptodate":
                rel = full_release()
                rel["tag_name"] = "v2.0.0"
                self._send(200, json.dumps(rel))
            elif sc == "missing_asset":
                rel = full_release()
                rel["assets"] = [a for a in rel["assets"] if not a["name"].endswith(".sha256")]
                self._send(200, json.dumps(rel))
            elif sc == "prerelease":
                rel = full_release()
                rel["prerelease"] = True
                self._send(200, json.dumps(rel))
            elif sc == "draft":
                rel = full_release()
                rel["draft"] = True
                self._send(200, json.dumps(rel))
            elif sc == "malformed":
                self._send(200, "not json at all")
            elif sc == "rate_limited":
                self._send(403, json.dumps({"message": "API rate limit exceeded"}))
            elif sc == "server_error":
                self._send(500, json.dumps({"message": "boom"}))
            else:
                self._send(404, json.dumps({"message": "unknown scenario"}))
            return
        if p.startswith("/asset/"):
            name = p[len("/asset/"):]
            if self.scenario == "missing_asset" and name.endswith(".sha256"):
                self._send(404, "missing")
                return
            if name.endswith(".sha256"):
                path = self.sha_path or repo_file(SHA_TXT)
                self._send(200, open(path, "rb").read(), "text/plain")
                return
            if name.endswith(".dmg"):
                path = self.dmg_path or repo_file(DMG)
                self._send(200, open(path, "rb").read(), "application/octet-stream")
                return
            self._send(404, "missing")
            return
        self._send(404, json.dumps({"message": "not found"}))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--scenario", default="ok")
    ap.add_argument("--capture", default="")
    ap.add_argument("--port", type=int, default=0)
    ap.add_argument("--dmg", default="", help="serve this file as the .dmg asset")
    ap.add_argument("--sha", default="", help="serve this file as the .sha256 asset")
    args = ap.parse_args()
    Handler.scenario = args.scenario
    Handler.capture = args.capture or None
    Handler.dmg_path = args.dmg or None
    Handler.sha_path = args.sha or None
    srv = HTTPServer(("127.0.0.1", args.port), Handler)
    port = srv.server_address[1]
    print("PORT %d" % port, flush=True)
    print("ASSET_BASE http://127.0.0.1:%d/asset" % port, flush=True)
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    try:
        sys.stdin.read()
    except Exception:
        pass
    srv.shutdown()


if __name__ == "__main__":
    main()
