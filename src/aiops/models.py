"""Core data types.

Why this module exists: every other module speaks in these types, so the
simulator, correlation, triage, RAG and ticket code cannot drift apart on
field names. Removing it would scatter dict shapes across the codebase.
"""
from dataclasses import dataclass, field

SEVERITY_RANK = {"P1": 1, "P2": 2, "P3": 3, "P4": 4}


@dataclass(frozen=True)
class CatalogueEntry:
    """One alarm type and its deterministic operational handling."""

    alarm_code: str
    domain: str
    alarm_name: str
    default_severity: str
    likely_causes: str
    owning_team: str
    first_action: str
    escalate_to: str


@dataclass(frozen=True)
class AlarmEvent:
    """One alarm occurrence at a site. `scenario_id` is None for a lone alert."""

    alarm_code: str
    domain: str
    alarm_name: str
    severity: str
    site_id: str
    region: str
    timestamp: str
    scenario_id: str | None = None


@dataclass
class Incident:
    """Alarms clubbed into one operational incident."""

    alarms: list[AlarmEvent]
    scenario: dict | None  # golden scenario dict, or None for a single alert

    @property
    def severity(self) -> str:
        # Derived from alarms only. Reading scenario["expected"] here would
        # leak ground truth into the product path (see triage.py honesty rule).
        return min((a.severity for a in self.alarms), key=SEVERITY_RANK.__getitem__)

    @property
    def is_single_alert(self) -> bool:
        return self.scenario is None


@dataclass
class Ticket:
    """Auto-created incident ticket. Assignment is a separate human step."""

    number: str
    title: str
    severity: str
    site_id: str
    region: str
    service_ci: str
    assignment_group: str
    probable_cause: str
    first_action: str
    escalation: str
    citations: list[str] = field(default_factory=list)
    # Visible RAG evidence (query, ranked chunks, scores) - see rag.rag_trace.
    rag_trace: dict = field(default_factory=dict)
    explanation: str = ""
    explanation_source: str = ""
    work_log: list[str] = field(default_factory=list)
    status: str = "New - awaiting assignment"

    def assign(self) -> None:
        """The one button the engineer presses. Idempotent by design."""
        if self.status.startswith("Assigned"):
            return
        self.status = f"Assigned to {self.assignment_group}"
        self.work_log.append(f"Assigned to {self.assignment_group} by engineer approval.")
