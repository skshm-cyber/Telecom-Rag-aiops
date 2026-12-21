"""Vercel serverless entry point: the REAL Python pipeline, hosted free.

Why this file exists: GitHub Pages can only serve static files, so the demo
there runs a JavaScript mirror. Vercel Hobby runs Python serverless
functions (no card), so this entry point exposes the actual pipeline -
correlation, triage, hybrid BM25+embedding RAG over the runbooks, ticket
creation - behind the same routes the local server serves:
GET / (demo), GET /api/health, GET /api/burst, GET /api/single,
GET /api/tickets, POST /api/assign.

How: Vercel's Python runtime looks for a class named ``handler`` that
subclasses ``BaseHTTPRequestHandler``. Our local server's Handler already
is exactly that, so we reuse it unchanged - one implementation, no drift
between local, Docker and hosted behaviour. vercel.json rewrites every
path to this function and bundles src/, app/ and the data files the
pipeline reads (catalogue, scenarios, runbooks) via includeFiles.

Serverless caveat (honest): the filesystem is read-only except /tmp, so
the ticket queue lives in /tmp and resets on cold start / new instance.
That is fine for a showcase; local/Docker runs keep the persistent
data/ticket_queue.json. Ticket numbers (INC1001...) also restart per
cold instance for the same reason.
"""
import os
import sys
from pathlib import Path
from urllib.parse import urlparse, urlunsplit

ROOT = Path(__file__).resolve().parent.parent

# Must be set BEFORE importing aiops.server: it builds the TicketStore at
# import time, and the default data/ path is read-only on Vercel.
os.environ.setdefault("AIOPS_TICKET_STORE", "/tmp/ticket_queue.json")
sys.path.insert(0, str(ROOT / "src"))

from aiops.server import Handler  # noqa: E402  (env/path setup must come first)


class handler(Handler):
    """Vercel contract: lowercase ``handler`` subclassing the local Handler."""

    def _normalise_path(self) -> None:
        # Rewrites normally preserve the original path in self.path, but if
        # Vercel hands us the function path (/api/index or /api/index.py,
        # optionally followed by the real route), map it back so routing in
        # the shared Handler sees /, /api/burst, ... as locally.
        parsed = urlparse(self.path)
        path = parsed.path
        for prefix in ("/api/index.py", "/api/index"):
            if path == prefix:
                path = "/"
                break
            if path.startswith(prefix + "/"):
                path = path[len(prefix):]
                break
        self.path = urlunsplit(("", "", path, parsed.query, ""))

    def do_GET(self):
        self._normalise_path()
        super().do_GET()

    def do_POST(self):
        self._normalise_path()
        super().do_POST()
