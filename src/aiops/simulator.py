"""Synthetic alarm simulator.

Why synthetic: real operator alarm dumps are confidential and not publicly
available (see DECISIONS.md). A seeded simulator gives reproducible alarm
storms with known root causes, which is what makes evaluation possible.
Removing it leaves nothing to demo or measure.
"""
import random
from datetime import datetime, timedelta

from .models import AlarmEvent, CatalogueEntry

REGIONS = [
    ("Delhi NCR", "DEL"), ("Mumbai", "MUM"), ("Bengaluru", "BLR"),
    ("Hyderabad", "HYD"), ("Chennai", "CHN"), ("Kolkata", "KOL"),
    ("Pune", "PUN"), ("Ahmedabad", "AMD"),
]


def _site(rng: random.Random) -> tuple[str, str]:
    region, code = rng.choice(REGIONS)
    return region, f"{code}-AGG-{rng.randint(1, 40):03d}"


def _event(entry: CatalogueEntry, site: str, region: str, when: datetime,
           scenario_id: str | None) -> AlarmEvent:
    return AlarmEvent(entry.alarm_code, entry.domain, entry.alarm_name,
                      entry.default_severity, site, region,
                      when.strftime("%H:%M"), scenario_id)


def generate_burst(catalogue: dict[str, CatalogueEntry], scenarios: list[dict],
                   count: int, rng: random.Random) -> tuple[list[AlarmEvent], dict]:
    """Pick a random scenario and emit `count` alarms from it.

    If count exceeds the scenario's alarms, extra alarms are sampled from the
    catalogue as noise - real storms contain unrelated alarms, and the
    correlation step must not be tested only on clean input.
    """
    scenario = rng.choice(scenarios)
    region, site = _site(rng)
    start = datetime(2027, 1, 10, 9, 14)
    codes = list(scenario["alarms"])
    while len(codes) < count:
        codes.append(rng.choice(list(catalogue)))
    codes = codes[:count]
    events = [_event(catalogue[c], site, region, start + timedelta(minutes=2 * i),
                     scenario["scenario_id"]) for i, c in enumerate(codes)]
    return events, scenario


def generate_single(catalogue: dict[str, CatalogueEntry],
                    rng: random.Random) -> list[AlarmEvent]:
    """One lone alert with no scenario: the investigate-it-yourself path."""
    region, site = _site(rng)
    entry = rng.choice(list(catalogue.values()))
    return [_event(entry, site, region, datetime(2027, 1, 10, 9, 14), None)]
