# Architecture

```
[Simulator] --alarm burst--> [Correlation] --> [Deterministic triage]
                                                     |  team/action/escalation
[Runbooks] --BM25 + TF-IDF/SVD embeddings--> [Hybrid RAG] --citations--> [Ticket builder]
                                                     |
                                          [Explanation: Ollama or labelled template]
                                                     |
                                          [Ticket: auto-created]
                                                     |
                                          [Human presses Assign]
```

## Modules (src/aiops/)

- `models.py` — shared types (CatalogueEntry, AlarmEvent, Incident, Ticket).
  One vocabulary for every stage; removing it scatters dict shapes everywhere.
- `catalogue.py` — loads CSV/JSON data. Data stays human-reviewable; code reads it.
- `simulator.py` — seeded synthetic bursts + single alerts. Reproducible storms
  with known root causes; without it there is nothing to demo or measure.
- `correlation.py` — clubs alarms into one incident (single alert = its own path).
  Explicit stage so it can later become time-window/topology correlation.
- `triage.py` — deterministic severity/team/first-action/escalation. The safety
  boundary: a model never invents ownership or actions.
- `rag.py` — BM25 + hybrid (RRF) retrieval over runbook sections, cited
  output, abstention threshold. Contract a Chroma version must beat.
- `embeddings.py` — TF-IDF+SVD (LSA) dense embeddings, cosine search,
  sparse fallback without numpy. Real embeddings, no model download.
- `explain.py` — grounded cited narrative: Ollama if OLLAMA_HOST reachable,
  else clearly-labelled deterministic template. Never fakes LLM output.
- `server.py` — stdlib API (/api/burst, /api/single, /api/assign, /api/health)
  serving the demo wired to the real pipeline. No FastAPI dependency.
- `evaluate.py` — retrieval comparison + triage accuracy + abstention checks.
- `ticket.py` — auto-selects title, site ID, service CI, assignment group,
  work log. The product surface; human step is only Assign.
- `pipeline.py` — the one place defining stage order. `cli.py` demos it.
- `app/index.html` — API-first (real Python pipeline when served); embedded
  JS mirror as offline fallback so the demo works in a viva room.

## Interfaces

1. **Alerts interface** — choose burst size, generate random scenario alarms
   (or a single alert), alarms appear with time/severity/team.
2. **Ticket interface** — ticket auto-created with all fields filled and work
   log appended; the engineer only presses **Assign** (idempotent).
