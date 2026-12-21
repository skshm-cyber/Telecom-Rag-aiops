"""Evaluation harness: retrieval comparison + triage accuracy + abstention.

Run: PYTHONPATH=src python3 -m aiops.evaluate
Writes docs/evaluation-results.json and prints a summary.

Honesty rules: queries use alarm domains/names only (no codes, no root
cause); triage is scored against golden expected team/severity but triage
code never reads them.
"""
import json
from pathlib import Path

from .catalogue import load_catalogue, load_scenarios
from .correlation import correlate
from .embeddings import TfidfSvdIndex
from .models import AlarmEvent
from .rag import BM25Index, HybridIndex, load_chunks, retrieve_hybrid
from .triage import triage

RESULTS = Path(__file__).resolve().parents[2] / "docs" / "evaluation-results.json"


def _incident(scenario, catalogue):
    events = [AlarmEvent(c, catalogue[c].domain, catalogue[c].alarm_name,
                         catalogue[c].default_severity, "TEST-AGG-001", "Test",
                         "09:14", scenario["scenario_id"])
              for c in scenario["alarms"]]
    return correlate(events, scenario)


def main() -> None:
    catalogue, scenarios, chunks = load_catalogue(), load_scenarios(), load_chunks()
    runbook_text = {}
    for c in chunks:
        runbook_text[c["source"]] = runbook_text.get(c["source"], "") + c["text"]
    indexes = {"bm25": BM25Index(chunks), "embeddings_tfidf_svd": TfidfSvdIndex(chunks),
               "hybrid_rrf": HybridIndex(chunks)}
    hits = {k: 0 for k in indexes}
    team_ok = sev_ok = abstained = 0
    per_scenario = []
    for s in scenarios:
        incident = _incident(s, catalogue)
        query = " ".join(f"{a.domain} {a.alarm_name}" for a in incident.alarms)
        for name, idx in indexes.items():
            top = idx.search(query, top_k=1)
            if top and any(c in runbook_text[top[0]["source"]] for c in s["alarms"]):
                hits[name] += 1
        result = triage(incident, catalogue)
        team_ok += result["owning_team"] == s["expected"]["owning_team"]
        sev_ok += result["severity"] == s["expected"]["severity"]
        if not retrieve_hybrid(indexes["hybrid_rrf"], incident):
            abstained += 1
        per_scenario.append({
            "scenario": s["scenario_id"], "alarms": s["alarms"],
            "expected_team": s["expected"]["owning_team"],
            "triage_team": result["owning_team"],
            "team_ok": result["owning_team"] == s["expected"]["owning_team"],
            "expected_severity": s["expected"]["severity"],
            "triage_severity": result["severity"],
            "severity_ok": result["severity"] == s["expected"]["severity"],
            "confidence": result["confidence"],
        })
    # Ambiguous probe: nonsense query must abstain.
    nonsense = correlate([AlarmEvent("GEN-001", "Unknown", "banana smoothie recipe",
                                     "P3", "TEST-AGG-001", "Test", "09:14")], None)
    nonsense_abstains = not retrieve_hybrid(indexes["hybrid_rrf"], nonsense)
    # Hard/ambiguous scenarios: correct behaviour is abstaining on root
    # cause when evidence conflicts, and NOT abstaining on clear storms.
    hard_path = Path(__file__).resolve().parents[2] / "data" / "hard_scenarios.json"
    hard = json.loads(hard_path.read_text(encoding="utf-8"))
    hard_rows, hard_ok = [], 0
    for h in hard:
        incident = _incident(h, catalogue)
        if len(h["alarms"]) == 1:
            incident = correlate(incident.alarms, None)
        result = triage(incident, catalogue)
        abstained_cause = "abstain" in result["confidence"]
        ok = abstained_cause == h["expect_abstain_cause"]
        hard_ok += ok
        hard_rows.append({"scenario": h["scenario_id"], "title": h["title"],
                          "expected_abstain": h["expect_abstain_cause"],
                          "abstained": abstained_cause, "ok": ok,
                          "confidence": result["confidence"]})
    out = {
        "scenarios": len(scenarios),
        "retrieval_top1": {k: f"{v}/{len(scenarios)}" for k, v in hits.items()},
        "triage_team_accuracy": f"{team_ok}/{len(scenarios)}",
        "triage_severity_accuracy": f"{sev_ok}/{len(scenarios)}",
        "hybrid_abstentions_on_golden": abstained,
        "nonsense_query_abstains": nonsense_abstains,
        "hard_scenario_abstention": f"{hard_ok}/{len(hard)}",
        "hard_scenarios": hard_rows,
        "per_scenario": per_scenario,
        "note": "Synthetic set is easy; numbers are a floor, not a production claim.",
    }
    RESULTS.write_text(json.dumps(out, indent=2))
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
