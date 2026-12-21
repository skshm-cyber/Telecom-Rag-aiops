"""Behaviour tests. Run: PYTHONPATH=src python3 -m unittest discover tests"""
import random
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from aiops.catalogue import load_catalogue, load_scenarios
from aiops.correlation import correlate
from aiops.pipeline import Pipeline
from aiops.rag import BM25Index, load_chunks, retrieve_for_incident
from aiops.simulator import generate_burst, generate_single
from aiops.triage import triage


class TestData(unittest.TestCase):
    def test_catalogue_and_scenarios_consistent(self):
        catalogue, scenarios = load_catalogue(), load_scenarios()
        self.assertEqual(len(catalogue), 27)
        self.assertEqual(len(scenarios), 30)
        for s in scenarios:
            for code in s["alarms"]:
                self.assertIn(code, catalogue, f"{s['scenario_id']} uses unknown {code}")

    def test_every_alarm_code_covered_by_a_runbook(self):
        text = " ".join(c["text"] for c in load_chunks())
        for code in load_catalogue():
            self.assertIn(code, text, f"no runbook mentions {code}")


class TestFlow(unittest.TestCase):
    def setUp(self):
        self.pipe = Pipeline()

    def test_burst_clubs_into_one_assigned_ticket(self):
        events, ticket = self.pipe.run_burst(5, seed=7)
        self.assertEqual(len(events), 5)
        self.assertTrue(ticket.number.startswith("INC"))
        self.assertIn(ticket.site_id, ticket.service_ci)
        self.assertEqual(ticket.status, "New - awaiting assignment")
        ticket.assign()
        self.assertTrue(ticket.status.startswith("Assigned to "))
        ticket.assign()  # idempotent: double-press must not duplicate work log
        self.assertEqual(sum("by engineer approval" in w for w in ticket.work_log), 1)

    def test_single_alert_abstains_on_root_cause(self):
        events, ticket = self.pipe.run_single(seed=3)
        self.assertEqual(len(events), 1)
        self.assertIn("Unknown - single alert", ticket.probable_cause)
        self.assertTrue(ticket.assignment_group)

    def test_burst_of_one_is_single_alert_path(self):
        events, scenario = generate_burst(self.pipe.catalogue, self.pipe.scenarios,
                                          1, random.Random(1))
        incident = correlate(events, scenario)
        self.assertTrue(incident.is_single_alert)
        self.assertIn("abstain", triage(incident, self.pipe.catalogue)["confidence"])

    def test_retrieval_top1_on_golden_scenarios(self):
        # Relevance is judged at runbook level: the top cited section's
        # runbook must cover at least one alarm in the scenario. Query uses
        # alarm names/domains only (no codes, no known root cause).
        chunks = load_chunks()
        index = BM25Index(chunks)
        catalogue = self.pipe.catalogue
        runbook_text = {}
        for chunk in chunks:
            runbook_text[chunk["source"]] = runbook_text.get(chunk["source"], "") + chunk["text"]
        hits = 0
        for s in self.pipe.scenarios:
            events = [type("E", (), {"domain": catalogue[c].domain,
                                     "alarm_name": catalogue[c].alarm_name})()
                      for c in s["alarms"]]
            incident = correlate(events, s)  # type: ignore[arg-type]
            results = retrieve_for_incident(index, incident)
            if results and any(c in runbook_text[results[0]["source"]]
                               for c in s["alarms"]):
                hits += 1
        self.assertGreaterEqual(hits, 29, f"retrieval top-1 {hits}/30")


if __name__ == "__main__":
    unittest.main()


class TestEmbeddingsHybridExplain(unittest.TestCase):
    def test_embedding_search_finds_mme_runbook(self):
        from aiops.embeddings import TfidfSvdIndex
        idx = TfidfSvdIndex(load_chunks())
        top = idx.search("MME attach success degradation", top_k=1)
        self.assertEqual(top[0]["source"], "mme-attach-degradation")

    def test_hybrid_abstains_on_nonsense(self):
        from aiops.models import AlarmEvent
        from aiops.rag import HybridIndex, retrieve_hybrid
        incident = correlate([AlarmEvent("GEN-001", "Unknown",
                                         "banana smoothie recipe", "P3",
                                         "TST-AGG-001", "Test", "09:14")], None)
        self.assertEqual(retrieve_hybrid(HybridIndex(load_chunks()), incident), [])

    def test_triage_never_reads_ground_truth(self):
        # Poison the scenario: triage output must not contain the fake cause.
        catalogue, scenarios = load_catalogue(), load_scenarios()
        s = dict(scenarios[0]); s["root_cause"] = "POISONED-CAUSE"
        s["expected"] = {**s["expected"], "owning_team": "POISONED-TEAM"}
        events, _ = generate_burst(catalogue, [s], 3, random.Random(5))
        result = triage(correlate(events, s), catalogue)
        self.assertNotIn("POISONED", str(result))

    def test_demo_page_embeds_no_ground_truth(self):
        # The self-contained demo ships scenario alarms only; an examiner
        # viewing source must not find root causes or expected answers.
        page = (Path(__file__).resolve().parents[1] / "app" / "index.html").read_text()
        self.assertNotIn('"root_cause":', page)
        self.assertNotIn('"expected":', page)

    def test_explanation_labelled_and_cited(self):
        events, ticket = Pipeline().run_burst(5, seed=7)
        self.assertTrue(ticket.explanation)
        self.assertIn("template", ticket.explanation_source)  # no Ollama in test env
        self.assertIn("Sources:", ticket.explanation)


class TestHardScenariosAndStore(unittest.TestCase):
    def test_hard_scenario_abstention(self):
        import json
        from aiops.models import AlarmEvent
        catalogue = load_catalogue()
        hard = json.loads((Path(__file__).resolve().parents[1]
                           / "data" / "hard_scenarios.json").read_text())
        for h in hard:
            events = [AlarmEvent(c, catalogue[c].domain, catalogue[c].alarm_name,
                                 catalogue[c].default_severity, "TST-AGG-001",
                                 "Test", "09:14") for c in h["alarms"]]
            incident = correlate(events, None if len(events) == 1 else h)
            abstained = "abstain" in triage(incident, catalogue)["confidence"]
            self.assertEqual(abstained, h["expect_abstain_cause"], h["scenario_id"])

    def test_ticket_store_persists_and_assigns(self):
        import tempfile
        from aiops.store import TicketStore
        _, ticket = Pipeline().run_burst(3, seed=11)
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "queue.json"
            TicketStore(path).add(ticket)
            reopened = TicketStore(path)  # simulates server restart
            self.assertEqual(reopened.get(ticket.number).number, ticket.number)
            reopened.assign(ticket.number)
            self.assertTrue(TicketStore(path).get(ticket.number)
                            .status.startswith("Assigned"))
            self.assertIsNone(reopened.assign("INC9999"))


class TestRagVisibility(unittest.TestCase):
    """RAG must be visible: trace with ranked chunks/scores, honest abstention."""

    def test_rag_search_returns_ranked_chunks_with_scores(self):
        trace = Pipeline().rag_search("MME attach failure")
        self.assertFalse(trace["abstained"])
        self.assertEqual(trace["results"][0]["source"], "mme-attach-degradation")
        self.assertEqual(trace["results"][0]["rank"], 1)
        for hit in trace["results"]:
            self.assertIn("chunk_id", hit)
            self.assertGreater(hit["bm25_score"], 0)
            self.assertTrue(hit["snippet"])

    def test_rag_search_abstains_on_nonsense(self):
        trace = Pipeline().rag_search("banana smoothie recipe xyzzy")
        self.assertTrue(trace["abstained"])
        self.assertEqual(trace["results"], [])

    def test_burst_ticket_carries_rag_trace(self):
        _, ticket = Pipeline().run_burst(5, seed=7)
        self.assertTrue(ticket.rag_trace["query"])
        self.assertEqual(len(ticket.rag_trace["results"]), len(ticket.citations))
