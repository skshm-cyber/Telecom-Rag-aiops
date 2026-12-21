"""End-to-end pipeline: burst -> correlate -> triage -> retrieve -> ticket.

Why one small orchestrator: each stage is independently testable, and this
file is the single place that defines their order. The web app mirrors this
flow in JavaScript; the CLI and tests call it directly.
"""
import random

from .catalogue import load_catalogue, load_scenarios
from .correlation import correlate
from .models import Ticket
from .explain import explain
from .rag import HybridIndex, incident_query, load_chunks, rag_trace
from .simulator import generate_burst, generate_single
from .ticket import build_ticket
from .triage import triage


class Pipeline:
    def __init__(self):
        self.catalogue = load_catalogue()
        self.scenarios = load_scenarios()
        self.index = HybridIndex(load_chunks())

    def run_burst(self, count: int, seed: int | None = None) -> tuple[list, Ticket]:
        rng = random.Random(seed)
        events, scenario = generate_burst(self.catalogue, self.scenarios, count, rng)
        return events, self._finish(events, scenario)

    def rag_search(self, query: str) -> dict:
        """Direct runbook search for GET /api/rag - RAG, visible on demand."""
        return rag_trace(self.index, query)

    def run_single(self, seed: int | None = None) -> tuple[list, Ticket]:
        rng = random.Random(seed)
        events = generate_single(self.catalogue, rng)
        return events, self._finish(events, None)

    def _finish(self, events, scenario) -> Ticket:
        incident = correlate(events, scenario)
        result = triage(incident, self.catalogue)
        trace = rag_trace(self.index, incident_query(incident))
        citations = [{"source": r["source"], "section": r["title"]}
                     for r in trace["results"]]
        ticket = build_ticket(incident, result, citations)
        ticket.rag_trace = trace
        exp = explain(result, citations, [a.alarm_name for a in incident.alarms])
        ticket.explanation, ticket.explanation_source = exp["text"], exp["source"]
        ticket.work_log.append(f"Explanation ({exp['source']}): {exp['text']}")
        return ticket
