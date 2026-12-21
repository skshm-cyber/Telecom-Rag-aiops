"""Local API server (stdlib http.server - no FastAPI dependency needed).

Why: the two-interface demo must run the REAL Python pipeline (embeddings,
hybrid RAG, explanation), not only mirrored JS. FastAPI would add dependency
weight for three endpoints; stdlib keeps Docker tiny and viva-proof.
Endpoints: GET / (app), GET /api/burst?count=5&seed=7, GET /api/single,
GET /api/tickets (persistent queue), POST /api/assign {ticket_number}
(idempotent, persisted to data/ticket_queue.json via store.py).
Run: PYTHONPATH=src python3 -m aiops.server [port]
"""
import json
import sys
from dataclasses import asdict
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import urlparse, parse_qs

from .pipeline import Pipeline
from .store import TicketStore

APP = Path(__file__).resolve().parents[2] / "app" / "index.html"
PIPE = Pipeline()
STORE = TicketStore()


def _payload(events, ticket) -> dict:
    STORE.add(ticket)
    return {"alarms": [asdict(e) for e in events], "ticket": asdict(ticket)}


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):  # keep demo console clean
        pass

    def _json(self, obj, code=200):
        body = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        url = urlparse(self.path)
        q = parse_qs(url.query)
        try:
            seed = int(q["seed"][0]) if "seed" in q else None
            count = max(1, min(10, int(q.get("count", ["5"])[0])))
        except ValueError:
            return self._json({"error": "count and seed must be integers"}, 400)
        if url.path == "/":
            body = APP.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        elif url.path == "/api/burst":
            self._json(_payload(*PIPE.run_burst(count, seed)))
        elif url.path == "/api/single":
            self._json(_payload(*PIPE.run_single(seed)))
        elif url.path == "/api/tickets":
            self._json({"tickets": STORE.list()})
        elif url.path == "/api/health":
            self._json({"ok": True, "tickets": len(STORE.tickets)})
        else:
            self._json({"error": "not found"}, 404)

    def do_POST(self):
        if urlparse(self.path).path != "/api/assign":
            return self._json({"error": "not found"}, 404)
        try:
            data = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
        except (ValueError, TypeError):
            return self._json({"error": "invalid JSON body"}, 400)
        ticket = STORE.assign(str(data.get("ticket_number", "")))
        if ticket is None:
            return self._json({"error": "unknown ticket"}, 404)
        self._json({"ticket": asdict(ticket)})


def main() -> None:
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8080
    print(f"Serving http://localhost:{port}  (Ctrl-C to stop)")
    HTTPServer(("0.0.0.0", port), Handler).serve_forever()


if __name__ == "__main__":
    main()
