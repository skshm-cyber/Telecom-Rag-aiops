"""Persistent ticket queue (JSON file).

Why: a ticketing tool that forgets tickets on restart is a demo prop, not a
tool. Storing the queue as one JSON file keeps the stdlib-only rule (no
database dependency) while making Assign survive restarts and letting the UI
show a real queue. Removing it reverts to in-memory-only tickets.
Path override: AIOPS_TICKET_STORE env var (tests use a temp file).
"""
import json
import os
from dataclasses import asdict
from pathlib import Path

from .models import Ticket

DEFAULT_PATH = Path(__file__).resolve().parents[2] / "data" / "ticket_queue.json"


class TicketStore:
    def __init__(self, path: Path | None = None):
        self.path = Path(os.environ.get("AIOPS_TICKET_STORE", path or DEFAULT_PATH))
        self.tickets: dict[str, Ticket] = {}
        if self.path.exists():
            try:
                for row in json.loads(self.path.read_text(encoding="utf-8")):
                    self.tickets[row["number"]] = Ticket(**row)
            except (ValueError, TypeError, KeyError):
                # Corrupt queue must not crash the demo; start empty.
                self.tickets = {}

    def add(self, ticket: Ticket) -> Ticket:
        self.tickets[ticket.number] = ticket
        self._save()
        return ticket

    def get(self, number: str) -> Ticket | None:
        return self.tickets.get(number)

    def assign(self, number: str) -> Ticket | None:
        ticket = self.tickets.get(number)
        if ticket is None:
            return None
        ticket.assign()  # idempotent
        self._save()
        return ticket

    def list(self) -> list[dict]:
        return [asdict(t) for t in self.tickets.values()]

    def _save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.list(), indent=2), encoding="utf-8")
        tmp.replace(self.path)  # atomic: no half-written queue on crash
