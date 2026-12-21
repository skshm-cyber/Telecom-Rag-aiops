# Decisions and reasoning

Each decision records why, and what breaks if it is removed — so the code can
be defended line by line, not just described.

1. **Synthetic data, not real alarm dumps.** Operator logs are confidential and
   no openly licensed per-incident telecom alarm dataset exists. A generator
   gives exact ground truth (root cause known by construction), which released
   logs cannot. Remove this and there is no legal data and no evaluation.
2. **Deterministic team/action, LLM only explains.** Ownership and first action
   come from the reviewed catalogue. If a model guessed these, one hallucinated
   escalation destroys trust in the whole tool. This is the main safety design.
3. **RAG over runbooks, not "training on alarms".** Knowledge updates by adding
   documents, not retraining. Alarms are the query; runbooks are the knowledge.
   Citations make every explanation checkable.
4. **BM25 baseline before embeddings.** Dependency-free and reproducible; sets
   the bar Chroma + nomic-embed-text must beat, with the same input/output
   contract. Skipping the baseline would make "embeddings are better" unprovable.
5. **Abstention is a feature.** Single alerts and weak retrieval say "unknown /
   investigate" instead of inventing a cause. In operations, a confident wrong
   answer is worse than an honest escalation.
6. **Human presses Assign.** Automation prepares everything; a human commits.
   Matches real NOC accountability and the capstone's human-in-the-loop theme.
7. **Noise alarms in bursts.** Real storms contain unrelated alarms; testing
   only on clean scenario alarms would overstate correlation quality.
8. **Self-contained demo file.** Embedded data, no server/fetch. A demo that
   fails on venue Wi-Fi scores zero regardless of model quality.
9. **Stdlib-only Python.** No dependency rot before submission; Docker image
   stays tiny. FastAPI/Ollama arrive in the deployment phase, deliberately.
10. **Telecom over medical/finance.** Domain depth is defensible in viva;
    medical/finance bring sensitive-data and regulatory problems with no
    first-hand experience to answer follow-up questions.
11. **TF-IDF+SVD embeddings, hybrid with BM25.** No Ollama/torch in this VM;
    LSA embeddings are real dense vectors, deterministic, dependency-light
    (numpy optional, sparse fallback). Hybrid RRF keeps BM25 precision +
    semantic recall. Measured: BM25 29/30, embeddings 27/30, hybrid 29/30 —
    embeddings alone do NOT beat BM25 on this small corpus, and we say so.
    Removing embeddings loses paraphrase robustness; removing BM25 loses
    exact-vocabulary precision. A nomic-embed-text swap keeps the contract.
12. **Honest triage (no ground-truth leak).** Triage/ticket derive only from
    alarms+catalogue; scenario root cause/expected are evaluation-only.
    A poisoned-scenario test enforces this. Without it, demo + metrics fake.
13. **Explanation interface + labelled template fallback.** Ollama if
    OLLAMA_HOST reachable, else deterministic template labelled as such.
    Never fake LLM output. Removing it loses narrative, not safety.
14. **Stdlib API server over FastAPI.** Three endpoints don't justify a
    dependency; UI uses real Python pipeline when served, JS mirror offline.
15. **Ambiguity-aware triage + hard scenarios.** Worst-severity team tie or
    3+ domains with no P1 anchor => abstain on root cause. Measured 8/8 on
    data/hard_scenarios.json (incl. clear-storm controls that must NOT
    abstain). Removing it makes conflicting alarms sound confident.
16. **Persistent ticket queue (store.py, JSON).** Assign survives restart;
    atomic writes; corrupt file starts empty instead of crashing. A queue
    that forgets is a prop. JSON over a database keeps stdlib-only.
17. **Server error handling.** Bad count/seed/JSON => 400, unknown ticket
    => 404, instead of stack traces. Demo robustness in a viva room.
18. **GUIDE.md as priority documentation.** Saksham must defend every part:
    what it does, what it helps, what breaks if removed, examiner Q&A.
19. **LLM is optional; automation is the core.** Correlation, severity,
    catalogue team/action/escalation, BM25/embedding runbook retrieval,
    ticket auto-fill and assignment all work with no LLM — they are
    deterministic automation and search. The LLM only adds grounded
    explanation, ambiguous-case reasoning and drafting. Removing the LLM
    loses readability, not correctness; removing the deterministic core
    would make the tool unsafe. Graceful degradation is tested via the
    labelled template fallback when `OLLAMA_HOST` is unset.
