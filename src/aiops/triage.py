"""Deterministic triage: severity, owning team, first action, escalation.

Why deterministic: an LLM must never invent which team owns an incident or
what the first action is. Those come from the catalogue an engineer reviewed.
The LLM/RAG layer only explains and cites.

Honesty rule: triage derives ONLY from the alarms + catalogue. It never reads
the scenario's known root cause / expected answer (ground truth), otherwise
evaluation would be circular and the demo would be faking intelligence.
The scenario is used only by the simulator (to generate alarms) and by the
evaluation harness (to score us).
"""
from collections import Counter

from .models import CatalogueEntry, Incident, SEVERITY_RANK


def triage(incident: Incident, catalogue: dict[str, CatalogueEntry]) -> dict:
    worst = worst_alarm(incident)
    entry = catalogue[worst.alarm_code]
    if incident.is_single_alert:
        # No corroborating alarms: no invented root cause. Say so plainly.
        return {
            "severity": entry.default_severity,
            "owning_team": entry.owning_team,
            "first_action": entry.first_action,
            "escalation": f"Escalate to {entry.escalate_to} if not recovering in 30 minutes",
            "probable_cause": "Unknown - single alert, owning team to investigate",
            "confidence": "low (abstain on root cause)",
        }
    # Multi-alarm: lead team = team owning the most severe alarms; ties broken
    # by alarm count for that team. Cause = catalogue likely causes of the
    # worst alarm, labelled probable, never certain.
    teams = Counter(catalogue[a.alarm_code].owning_team for a in incident.alarms
                    if a.severity == worst.severity)
    owning_team = teams.most_common(1)[0][0]
    # Ambiguity check: if the worst severity is shared by several teams, or
    # alarms span 3+ domains with no P1 anchor, the alarms may be coincidence
    # rather than one incident. Abstain on root cause instead of sounding
    # confident (measured on data/hard_scenarios.json). A P1 storm is exempt:
    # corroborated P1s in one burst are treated as one incident by NOC practice.
    domains = {a.domain for a in incident.alarms}
    counts = sorted(teams.values(), reverse=True)
    team_tie = len(counts) > 1 and counts[0] == counts[1]
    ambiguous = worst.severity != "P1" and (team_tie or len(domains) >= 3)
    if ambiguous:
        return {
            "severity": worst.severity,
            "owning_team": owning_team,
            "first_action": entry.first_action,
            "escalation": f"Escalate to {entry.escalate_to} if not recovering in 30 minutes",
            "probable_cause": ("Uncertain - alarms span multiple teams/domains with no "
                               "clear shared cause; lead team to investigate before "
                               "declaring root cause"),
            "confidence": "low (abstain on root cause)",
        }
    return {
        "severity": worst.severity,
        "owning_team": owning_team,
        "first_action": entry.first_action,
        "escalation": f"Escalate to {entry.escalate_to} if not recovering in 30 minutes",
        "probable_cause": f"Probable: {entry.likely_causes} (from {worst.alarm_code} catalogue entry)",
        "confidence": "high" if len(incident.alarms) >= 3 else "medium",
    }


def worst_alarm(incident: Incident):
    return min(incident.alarms, key=lambda a: SEVERITY_RANK[a.severity])
