# GUIDE — How this project works, in plain language

For Saksham. Read this before the viva. It explains what every part does,
what it helps, and what breaks if you remove it. Code details are in
`docs/ARCHITECTURE.md`; reasoning for each choice is in `docs/DECISIONS.md`;
numbers are in `docs/EVALUATION.md`.

## The aim (say this first)

> Help a telecom NOC engineer triage an alarm storm in minutes: correlate
> the alarms into one incident, identify probable root cause and severity,
> highlight which team to engage and the first action, cite runbook
> evidence, auto-create the ticket — and a human presses Assign.

## End-to-end flow (one burst, step by step)

1. **You press "Generate burst"** (choose how many alarms, 1–10), or
   "Single alert".
2. **Simulator** picks a random incident scenario (e.g. transport cut) and
   emits its alarms at one site, 2 minutes apart. If you asked for more
   alarms than the scenario has, extra random "noise" alarms are added —
   real storms are messy too.
3. **Correlation** clubs all alarms into ONE incident. A single alert stays
   a single-alert incident (different path, see below).
4. **Triage** decides severity, owning team, first action and escalation —
   from the alarm catalogue table only, never from a model guess.
5. **RAG retrieval** searches the 11 runbooks for sections matching these
   alarms and returns citations. If the match is weak, it abstains
   (cites nothing) instead of citing a wrong runbook.
6. **Explanation** writes a short summary from the triage facts + cited
   runbook text. Ollama LLM if configured; otherwise a clearly-labelled
   template. It never invents teams or actions.
7. **Ticket builder** auto-fills everything: ticket number, title, site ID,
   service CI, assignment group, probable cause, first action, escalation,
   citations, work log. Status: "New — awaiting assignment".
8. **You press Assign.** That is the only human step, and it is deliberate:
   automation prepares, a human commits. Pressing twice does nothing extra
   (idempotent). The ticket joins the persistent queue (panel 3) and
   survives server restarts.

Single-alert path: one alarm, no corroboration → ticket still created and
assigned to the owning team, but root cause says "Unknown — investigate"
and confidence is low. The system abstains instead of inventing a cause.

## Every part: what it does, what it helps, what breaks without it

### Data (`data/`)
- **alarm_catalogue.csv** — 27 alarm types (MME, PGW, SGW, HLR, HSS, MSC,
  IMS, AMF/SMF/UPF, platform, charging, security, RAN, power). Each row:
  severity, likely causes, owning team, first action, escalation.
  *Helps:* this is your domain knowledge in a spreadsheet you can review.
  *Without it:* no team/action mapping — the tool has nothing to say.
- **scenarios.json** — 30 golden incidents with known root cause and
  expected team/severity. *Helps:* makes accuracy measurable.
  *Without it:* only claims, no evaluation. Note: triage code never reads
  the expected answers; only the evaluator does (test-enforced).
- **hard_scenarios.json** — 8 ambiguous/conflicting cases where correct
  behaviour is abstaining on root cause (plus 2 clear controls).
  *Helps:* proves the system knows when it doesn't know. Currently 8/8.
- **runbooks/** — 11 full SOP documents (401 lines, 35-38 each: symptoms,
  impact, first checks, decision points, escalation, closure) covering
  all 27 alarm codes, written in our own words. *Helps:* the knowledge RAG retrieves and cites.
  *Without them:* explanations have no evidence.
- **alarm_events_1000.csv** — 1000 synthetic events in 402 incidents.
  *Helps:* volume/showcase and analysis. Not used by the live pipeline.

### Code (`src/aiops/`, one job per file)
- **models.py** — shared types (AlarmEvent, Incident, Ticket...).
  *Without it:* every file invents its own dict shape and they drift apart.
- **catalogue.py** — loads the CSV/JSON data. Keeps data human-reviewable
  instead of hard-coded in Python.
- **simulator.py** — seeded synthetic bursts + single alerts.
  *Without it:* nothing to demo or measure (real alarm dumps are
  confidential — that is why synthetic, see DECISIONS #1).
- **correlation.py** — clubs alarms into one incident. Separate step so it
  can later become time-window/topology correlation without touching the
  rest. *Without it:* every alarm becomes its own ticket — alarm flood.
- **triage.py** — deterministic severity/team/first-action/escalation, plus
  ambiguity detection: if worst-severity alarms tie across teams or span
  3+ domains with no P1 anchor, confidence drops and root cause abstains.
  *This is the safety boundary.* *Without it:* a model would guess
  ownership — one hallucinated escalation kills trust in the tool.
- **rag.py** — BM25 keyword retrieval + hybrid fusion, citations,
  abstention thresholds. Query = alarm domains+names only (never the known
  root cause — that would be cheating in evaluation).
- **embeddings.py** — TF-IDF+SVD (LSA) dense embeddings + cosine search.
  Real embeddings with no model download; same contract a future
  nomic-embed-text/Chroma swap must beat. Honest result: embeddings alone
  30/30, BM25 30/30, hybrid 30/30 after full-depth runbooks
  (was 27/29/29) — on this small, vocabulary-exact corpus, and we say so.
- **explain.py** — grounded narrative with citations. Ollama if
  `OLLAMA_HOST` is set and reachable, else labelled template.
  *Without it:* you lose the readable summary, not safety.
- **ticket.py** — auto-selects title, site ID, service CI
  (`<domain>-NODE-<site>`), assignment group, work log.
  *Without it:* engineer fills forms manually — the original pain.
- **store.py** — persistent ticket queue in one JSON file (atomic writes).
  *Without it:* tickets vanish on restart; queue panel is a prop.
- **pipeline.py** — the one place defining stage order:
  burst → correlate → triage → retrieve → explain → ticket.
- **server.py** — stdlib API (`/api/burst`, `/api/single`, `/api/tickets`,
  `/api/assign`, `/api/health`) serving the demo wired to the real Python
  pipeline, with 400/404 error handling. No FastAPI dependency to break.
- **cli.py** — same pipeline in the terminal. Useful if the browser fails.
- **evaluate.py** — retrieval comparison, triage accuracy, hard-scenario
  abstention, per-scenario table → `docs/evaluation-results.json`.

### Interfaces (`app/index.html`)
1. **Live alerts** (left): choose count, Generate burst / Single alert,
   alarms appear with time, severity, team.
2. **Auto-created ticket** (right): every field filled, work log appended,
   citations + explanation shown. You only press **Assign**.
3. **Ticket queue** (bottom): every ticket created, with assignment group
   and status; persisted server-side when served by Python.
Served by `server.py` it uses the real pipeline; opened as a file it falls
back to an embedded JS mirror (ground truth stripped) so the demo cannot
fail on venue Wi-Fi.

## Key logic in simple words

- **Severity** = worst alarm in the burst (P1 beats P2 beats P3).
- **Owning team** = team owning the most worst-severity alarms.
- **First action / escalation** = copied from that alarm's catalogue row.
- **Probable cause** = catalogue likely causes of the worst alarm, labelled
  "Probable", never certain. Ambiguous or single alert → "Unknown/Uncertain".
- **Citations** = top runbook sections from hybrid BM25+embedding search,
  only if they clear minimum scores; else abstain.
- **Assign** = human approval; idempotent; persisted.

## Can this be done without an LLM? Yes — and that is the design

Most of this system is ordinary automation, deliberately. Without any LLM
it still: correlates/clubs alarms into one incident, picks severity, looks
up owning team + first action + escalation in the catalogue, retrieves
runbook sections (BM25/embeddings are search, not an LLM), auto-fills the
ticket (title, site ID, service CI, assignment group, work log) and queues
it for your Assign press. That path is fast, predictable and auditable —
if the LLM is down, tickets are still created correctly.

The LLM earns its place only where rules are weak: explaining probable
cause in plain language for the bridge call, reasoning over ambiguous or
conflicting evidence, drafting incident updates, and handling unstructured
text (engineer notes, vendor emails, logs). It never decides team, action,
severity or assignment.

Viva line: *"Safety-critical decisions are deterministic and
catalogue-driven. The LLM only explains and drafts, with citations and
human approval. Without the LLM, automation still works; with it, triage
becomes explainable."* The current build proves this: with no
`OLLAMA_HOST` configured, the explanation falls back to a clearly labelled
template and the full pipeline + tests still pass.

## How to run / demo (2 minutes)

```bash
cd ~/workspace/telecom-aiops-incident-triage
PYTHONPATH=src python3 -m aiops.server 8080   # open http://localhost:8080
PYTHONPATH=src python3 -m unittest discover tests -v   # 13 tests
PYTHONPATH=src python3 -m aiops.evaluate               # numbers + table
PYTHONPATH=src python3 -m aiops.cli --count 5 --seed 7 # terminal demo
docker compose up --build                              # if Docker available
```
Demo script: generate a 5-alarm burst → point at correlation (5 alarms,
1 ticket) → team/first action from catalogue → runbook citations →
explanation → press Assign → show queue. Then Single alert → show honest
"Unknown" abstention. That contrast is the strongest viva moment.

## Likely examiner questions (short answers)

- **Where is the data from?** Synthetic by design. Operator alarm dumps are
  confidential and no openly licensed per-incident telecom dataset exists.
  A generator gives exact ground truth, which released logs cannot.
- **Did you train a model on alarms?** No. RAG indexes runbooks; alarms are
  the query. Knowledge updates by adding documents, not retraining.
- **Why not let the LLM decide the team?** Ownership/actions are
  deterministic from a reviewed catalogue. LLM only explains with
  citations. One hallucinated escalation destroys NOC trust.
- **Can this be done without an LLM?** Yes — correlation, severity,
  team/action, runbook retrieval, ticket creation and assignment are all
  deterministic automation/search. The LLM adds plain-language explanation,
  ambiguous-case reasoning and drafting. The system degrades gracefully:
  LLM down, tickets still correct (template fallback, tests pass).
- **Why BM25 if you have embeddings?** Baseline first, measured: BM25
  30/30, embeddings 30/30, hybrid 30/30 on 30 golden scenarios
  (after full-depth runbooks; was 29/27/29). Embeddings
  add paraphrase robustness; hybrid keeps both. Neural embeddings
  (nomic-embed-text/Chroma) are the next comparison, same contract.
- **What if it's unsure?** It abstains: single alerts and ambiguous
  multi-team bursts say Unknown/Uncertain with low confidence (8/8 on hard
  scenarios), weak retrieval cites nothing. Confident-wrong is worse.
- **How do you know triage isn't cheating?** Triage never reads scenario
  root cause/expected; a poisoned-scenario test enforces it, and the demo
  page ships with ground truth stripped.
- **Accuracy?** Team 30/30, severity 29/30, retrieval top-1 30/30 — on a
  synthetic set we call easy. Numbers are a floor, not production claims.
- **Why human Assign?** Accountability. Automation prepares everything;
  a human commits — matches real NOC practice and human-in-the-loop AIOps.
- **What next?** Neural embeddings comparison, harder scenarios, LLM
  faithfulness scoring, time-saved simulation, GitHub push (repo creation
  is Saksham's step; app cannot create repos).
