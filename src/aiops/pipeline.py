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
from .rag import HybridIndex, load_chunks, retrieve_hybrid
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

    def run_single(self, seed: int | None = None) -> tuple[list, Ticket]:
        rng = random.Random(seed)
        events = generate_single(self.catalogue, rng)
        return events, self._finish(events, None)

    def _finish(self, events, scenario) -> Ticket:
        incident = correlate(events, scenario)
        result = triage(incident, self.catalogue)
        citations = retrieve_hybrid(self.index, incident)
        ticket = build_ticket(incident, result, citations)
        exp = explain(result, citations, [a.alarm_name for a in incident.alarms])
        ticket.explanation, ticket.explanation_source = exp["text"], exp["source"]
        ticket.work_log.append(f"Explanation ({exp['source']}): {exp['text']}")
        return ticket
