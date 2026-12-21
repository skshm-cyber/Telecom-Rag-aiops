"""Clubbing alarms into one incident.

Why a separate step: correlation is the core AIOps claim (storm -> one
incident). Keeping it explicit means it can be evaluated and later replaced
with time-window/topology correlation without touching triage or ticketing.
"""
from .models import AlarmEvent, Incident


def correlate(events: list[AlarmEvent], scenario: dict | None) -> Incident:
    """Club a burst into one incident.

    A burst of 1, or a burst with no scenario, is a single-alert incident:
    it still gets a ticket, assigned to the owning team to investigate.
    """
    if len(events) == 1:
        return Incident(alarms=events, scenario=None)
    return Incident(alarms=events, scenario=scenario)
