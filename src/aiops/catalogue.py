"""Loading the alarm catalogue and golden scenarios.

Why: data lives in data/ (CSV/JSON a human can review in a spreadsheet),
code only reads it. Removing this module would hard-code alarms in Python,
which Saksham could no longer sanity-check as a telecom engineer.
"""
import csv
import json
from pathlib import Path

from .models import CatalogueEntry

DATA_DIR = Path(__file__).resolve().parents[2] / "data"


def load_catalogue(path: Path = DATA_DIR / "alarm_catalogue.csv") -> dict[str, CatalogueEntry]:
    with open(path, newline="", encoding="utf-8") as f:
        return {row["alarm_code"]: CatalogueEntry(**row) for row in csv.DictReader(f)}


def load_scenarios(path: Path = DATA_DIR / "scenarios.json") -> list[dict]:
    return json.loads(path.read_text(encoding="utf-8"))
