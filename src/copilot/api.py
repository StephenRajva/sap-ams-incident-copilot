"""Standard-library JSON API + static web UI.

python -m copilot.api [--port 8000]
  GET  /               web UI (web/index.html + compiled TypeScript in web/dist/)
  GET  /api/kb         list of runbooks
  POST /api/triage     {"text": "..."} -> decision, runbook, confidence, candidates, steps
  GET  /api/health     "ok"
"""
from __future__ import annotations

import argparse
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pandas as pd

from .engine import ROOT, Copilot, load_kb

WEB = ROOT / "web"
MAX_BODY = 64 * 1024


def make_handler(copilot: Copilot):
    class Handler(BaseHTTPRequestHandler):
        server_version = "sap-ams-copilot/1.0"

        def _send(self, status: int, body: bytes, ctype: str) -> None:
            self.send_response(status)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def _json(self, status: int, obj) -> None:
            self._send(status, json.dumps(obj).encode(), "application/json")

        def log_message(self, *args) -> None:   # keep test output quiet
            pass

        def do_GET(self) -> None:
            if self.path == "/api/health":
                return self._json(200, {"status": "ok"})
            if self.path == "/api/kb":
                return self._json(200, list(copilot.kb.values()))
            files = {"/": ("index.html", "text/html; charset=utf-8"), "/dist/app.js": ("dist/app.js", "text/javascript")}
            if self.path in files:
                name, ctype = files[self.path]
                return self._send(200, (WEB / name).read_bytes(), ctype)
            self._json(404, {"error": "not found"})

        def do_POST(self) -> None:
            if self.path != "/api/triage":
                return self._json(404, {"error": "not found"})
            length = int(self.headers.get("Content-Length") or 0)
            if length <= 0 or length > MAX_BODY:
                return self._json(413 if length > MAX_BODY else 400, {"error": "body required (max 64 KB)"})
            try:
                text = str(json.loads(self.rfile.read(length))["text"]).strip()
            except (ValueError, KeyError, TypeError):
                return self._json(400, {"error": 'expected JSON {"text": "..."}'})
            if not text:
                return self._json(400, {"error": "text is empty"})
            self._json(200, copilot.triage(text).to_dict())

    return Handler


def build_copilot() -> Copilot:
    history = pd.read_csv(ROOT / "data" / "tickets.csv")
    return Copilot(load_kb(), history)


def serve(port: int = 8000) -> ThreadingHTTPServer:
    return ThreadingHTTPServer(("0.0.0.0", port), make_handler(build_copilot()))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8000)
    srv = serve(ap.parse_args().port)
    print(f"SAP AMS copilot on http://localhost:{srv.server_address[1]}", flush=True)
    srv.serve_forever()
