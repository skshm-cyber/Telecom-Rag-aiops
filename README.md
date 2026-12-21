# Agentic AIOps for Telecom Core Network Incident Triage

IIT Roorkee Advanced PG Certificate in AI Engineering on Cloud and AIOps — capstone project.

**Aim:** help a telecom NOC engineer triage an alarm storm in minutes. Alarms are
correlated into one incident, probable root cause and severity are identified, the
owning team and first action are highlighted, runbook evidence is cited (RAG), a
ticket is auto-created — and a human presses **Assign**. Nothing executes without
human approval.

All data is **synthetic** (real operator alarm dumps are confidential). The domain
knowledge — alarm catalogue, team mapping, runbooks — comes from 4+ years of telecom
core operations (MSC, MME, PGW, HLR, IMS, 5G AMF/SMF/UPF).

## Deployment (free)

**Real Python + RAG backend — Vercel Hobby (free, no card).** Import this
repo in Vercel (framework preset **Other**, root directory `./`, no build
command) and `api/index.py` runs as a Python serverless function reusing
the exact local server handler: alarms → correlation → triage → hybrid
BM25+embedding RAG over the runbooks → auto-ticket, all server-side in
Python (`/`, `/api/health`, `/api/burst`, `/api/single`, `/api/tickets`,
`POST /api/assign`). `vercel.json` rewrites those routes to the function
and bundles `src/`, `app/` and the catalogue/scenarios/runbooks via
`includeFiles`; stdlib only, so nothing is installed. Honest serverless
caveat: the filesystem is read-only except `/tmp`, so the ticket queue
lives in `/tmp` and resets on cold start — local/Docker runs keep the
persistent queue. Every push to `main` auto-deploys.

**Static mirror — GitHub Pages: ▶ https://skshm-cyber.github.io/Telecom-Rag-aiops/**

Pages serves static files only, so that hosted demo runs the self-contained
JavaScript mirror of the pipeline (same catalogue, correlation, triage, RAG
citations and ticket logic, no server needed) — instant to open, never sleeps.
Use Pages for a quick look, Vercel for the real backend.

## Quick start

```bash
# Full working system: API + two-interface demo (real Python pipeline)
PYTHONPATH=src python3 -m aiops.server 8080   # then open http://localhost:8080
# Offline fallback: open app/index.html directly (embedded JS mirror)

# CLI demo (same pipeline in Python, stdlib only)
PYTHONPATH=src python3 -m aiops.cli --count 5 --seed 7
PYTHONPATH=src python3 -m aiops.cli --single

# Tests + evaluation (BM25 vs embeddings vs hybrid, triage accuracy)
PYTHONPATH=src python3 -m unittest discover tests -v
PYTHONPATH=src python3 -m aiops.evaluate

# Docker (app only; add --profile llm for Ollama explanation layer)
docker compose up --build     # http://localhost:8080
OLLAMA_HOST=http://ollama:11434 docker compose --profile llm up --build
```

## Layout

| Path | What | Why |
|---|---|---|
| `data/alarm_catalogue.csv` | 27 alarm types: severity, causes, owning team, first action, escalation | Human-reviewable domain knowledge |
| `data/scenarios.json` | 30 golden incidents with known root cause + expected triage | Makes evaluation possible |
| `data/runbooks/` | 11 full runbooks (401 lines: symptoms/impact/checks/decisions/escalation/closure) covering all 27 alarm codes | The knowledge RAG retrieves and cites |
| `data/alarm_events_1000.csv` | 1000 synthetic events, 402 incidents | Volume/showcase + analysis |
| `src/aiops/` | simulator, correlation, triage, rag, ticket, pipeline, cli | Small modules, one job each |
| `app/index.html` | Two-interface showcase (self-contained) | Demo that cannot fail on network |
| `tests/` | Behaviour + data-consistency + retrieval tests | Proof, not claims |
| `docs/` | Architecture, decisions, evaluation | Reasoning, recorded |
| `GUIDE.md` | Plain-language guide + examiner Q&A | Defend every part |

## Results so far

- Retrieval top-1 (30 golden): BM25 **30/30**, TF-IDF+SVD embeddings **30/30**,
  hybrid **30/30** (after full-depth runbooks; was 29/27/29). Triage team accuracy **30/30**, severity **29/30**.
- Explanation layer: Ollama when configured, else clearly-labelled template.
- 16/16 tests pass. Hard-scenario abstention **8/8**. See `GUIDE.md` (plain-language how-it-works),
  `docs/EVALUATION.md` for per-scenario table and honest caveats.

## Roadmap

1. Neural embeddings (Chroma + nomic-embed-text) vs current LSA/BM25/hybrid.
2. Harder evaluation: ambiguous/conflicting alarms, abstention rate, time saved.
3. ~~Push to GitHub~~ Done — live demo on GitHub Pages (link above).
