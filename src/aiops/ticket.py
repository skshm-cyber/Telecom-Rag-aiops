"""Auto-creating the incident ticket.

Why: the ticket is the product surface a NOC actually uses. Title, site ID,
service CI, assignment group and work log are all auto-selected here so the
engineer's only action is pressing Assign (human-in-the-loop by design).
"""
import itertools

from .models import Incident, Ticket
from .triage import worst_alarm

_counter = itertools.count(1001)


def build_ticket(incident: Incident, triage_result: dict,
                 citations: list[dict]) -> Ticket:
    worst = worst_alarm(incident)
    site = incident.alarms[0].site_id
    # Title derives from alarms only - never the scenario's known title.
    title_body = (f"{worst.alarm_name} + {len(incident.alarms)-1} correlated alarm(s) at {site}"
                  if len(incident.alarms) > 1 else f"{worst.alarm_name} at {site}")
    ticket = Ticket(
        number=f"INC{next(_counter)}",
        title=f"[{triage_result['severity']}] {title_body}",
        severity=triage_result["severity"],
        site_id=site,
        region=incident.alarms[0].region,
        service_ci=f"{worst.domain}-NODE-{site}",
        assignment_group=triage_result["owning_team"],
        probable_cause=triage_result["probable_cause"],
        first_action=triage_result["first_action"],
        escalation=triage_result["escalation"],
        citations=[f"{c['source']}#{c['section']}" for c in citations],
    )
    kind = "correlated burst" if len(incident.alarms) > 1 else "single alert"
    ticket.work_log = [
        f"{len(incident.alarms)} alarm(s) received and correlated into one incident ({kind}).",
        "Catalogue matched owning team and first action (deterministic).",
        ("Runbook citations: " + "; ".join(ticket.citations)) if ticket.citations
        else "No runbook above confidence threshold - abstained from citing.",
        f"Ticket {ticket.number} auto-created for {ticket.assignment_group}.",
        "Awaiting engineer to press Assign.",
    ]
    return ticket
