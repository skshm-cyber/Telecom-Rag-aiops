"""Runbook retrieval (BM25 baseline) with citations.

Why BM25 first: dependency-free, reproducible, and it sets the baseline an
embedding version (Chroma + nomic-embed-text, Saksham's local-rag stack)
must beat. Same contract either way: query in, cited sections out.
The query uses only alarm names/domains - never the known root cause -
otherwise evaluation would be cheating.
"""
import math
import re
from collections import Counter
from pathlib import Path

from .catalogue import DATA_DIR
from .models import Incident

TOKEN = re.compile(r"[a-z0-9]+")
# Below this score retrieval abstains instead of citing a weak match.
ABSTAIN_THRESHOLD = 2.0


def _tokens(text: str) -> list[str]:
    return TOKEN.findall(text.lower())


def load_chunks(runbook_dir: Path = DATA_DIR / "runbooks") -> list[dict]:
    """Split runbooks into cited sections (## headings, else whole file)."""
    chunks = []
    for path in sorted(runbook_dir.glob("*.md")):
        text = path.read_text(encoding="utf-8")
        parts = re.split(r"\n(?=## )", text)
        for part in parts:
            heading = part.strip().splitlines()[0].lstrip("# ").strip()
            chunks.append({"source": path.stem, "section": heading, "text": part})
    return chunks


class BM25Index:
    def __init__(self, chunks: list[dict]):
        self.chunks = chunks
        self.doc_tokens = [_tokens(c["text"]) for c in chunks]
        self.avg_len = sum(len(d) for d in self.doc_tokens) / max(len(chunks), 1)
        df = Counter()
        for doc in self.doc_tokens:
            df.update(set(doc))
        n = len(chunks)
        self.idf = {t: math.log(1 + (n - c + 0.5) / (c + 0.5)) for t, c in df.items()}

    def search(self, query: str, top_k: int = 3) -> list[dict]:
        q = _tokens(query)
        scored = []
        for chunk, doc in zip(self.chunks, self.doc_tokens):
            tf = Counter(doc)
            score = 0.0
            for term in q:
                if term not in tf:
                    continue
                denom = tf[term] + 1.5 * (0.25 + 0.75 * len(doc) / self.avg_len)
                score += self.idf.get(term, 0.0) * tf[term] * 2.5 / denom
            scored.append({**chunk, "score": round(score, 2)})
        return sorted(scored, key=lambda c: -c["score"])[:top_k]


def retrieve_for_incident(index: BM25Index, incident: Incident) -> list[dict]:
    query = " ".join(f"{a.domain} {a.alarm_name}" for a in incident.alarms)
    results = index.search(query)
    return [r for r in results if r["score"] >= ABSTAIN_THRESHOLD]


# --- Hybrid retrieval (BM25 + embeddings) ---------------------------------
# Why hybrid: BM25 is precise on exact alarm vocabulary; embeddings catch
# paraphrase. Reciprocal-rank fusion combines rankings without needing the
# two score scales to be comparable. Removing either half is measured in
# docs/EVALUATION.md, not assumed.
from .embeddings import TfidfSvdIndex  # noqa: E402

# Cosine below this = weak semantic match; abstain rather than cite noise.
EMBED_ABSTAIN_THRESHOLD = 0.15


class HybridIndex:
    def __init__(self, chunks: list[dict]):
        self.chunks = chunks
        self.bm25 = BM25Index(chunks)
        self.embeddings = TfidfSvdIndex(chunks)

    def search(self, query: str, top_k: int = 3) -> list[dict]:
        fused: dict[str, dict] = {}
        for rank, hit in enumerate(self.bm25.search(query, top_k=10)):
            key = hit["source"] + "#" + hit["section"]
            fused.setdefault(key, {**hit, "bm25_score": hit["score"],
                                   "embed_score": 0.0, "score": 0.0})
            fused[key]["score"] += 1.0 / (60 + rank + 1)
        for rank, hit in enumerate(self.embeddings.search(query, top_k=10)):
            key = hit["source"] + "#" + hit["section"]
            fused.setdefault(key, {**hit, "bm25_score": 0.0,
                                   "embed_score": hit["score"], "score": 0.0})
            fused[key]["embed_score"] = hit["score"]
            fused[key]["score"] += 1.0 / (60 + rank + 1)
        ranked = sorted(fused.values(), key=lambda c: -c["score"])[:top_k]
        for hit in ranked:
            hit["score"] = round(hit["score"], 4)
        return ranked


def incident_query(incident: Incident) -> str:
    """Retrieval query from alarm domains/names only - never root cause."""
    return " ".join(f"{a.domain} {a.alarm_name}" for a in incident.alarms)


def _snippet(text: str, limit: int = 240) -> str:
    """One-line preview so the UI can SHOW what was retrieved."""
    clean = " ".join(line.lstrip("# ").strip() for line in text.splitlines() if line.strip())
    return clean[:limit] + ("..." if len(clean) > limit else "")


def rag_trace(index: HybridIndex, query: str, top_k: int = 3) -> dict:
    """Visible retrieval trace: query, ranked chunks, scores, abstention.

    Why: citations alone look like magic. This trace is the evidence -
    anyone can see which runbook chunks matched, how strongly (BM25 keyword
    + embedding cosine, fused), and when retrieval abstains instead of
    citing a weak match. Same abstain rule as retrieve_hybrid: the top hit
    must clear a minimum semantic OR keyword score.
    """
    hits = index.search(query, top_k=top_k)
    abstained = (not hits or (hits[0]["embed_score"] < EMBED_ABSTAIN_THRESHOLD
                              and hits[0]["bm25_score"] < ABSTAIN_THRESHOLD))
    results = [] if abstained else [
        {"rank": i + 1,
         "chunk_id": f"{h['source']}#{h['section']}",
         "source": h["source"], "title": h["section"],
         "score": h["score"], "bm25_score": h["bm25_score"],
         "embed_score": round(h["embed_score"], 4),
         "snippet": _snippet(h["text"])}
        for i, h in enumerate(hits)]
    return {"query": query, "query_terms": sorted(set(_tokens(query))),
            "method": "hybrid BM25 + TF-IDF/SVD embeddings (reciprocal-rank fusion)",
            "abstained": abstained,
            "thresholds": {"embed_min": EMBED_ABSTAIN_THRESHOLD,
                           "bm25_min": ABSTAIN_THRESHOLD},
            "results": results,
            # Weak candidates shown only for transparency when abstaining.
            "candidates": [{"chunk_id": f"{h['source']}#{h['section']}",
                            "bm25_score": h["bm25_score"],
                            "embed_score": round(h["embed_score"], 4)}
                           for h in hits] if abstained else []}


def retrieve_hybrid(index: HybridIndex, incident: Incident) -> list[dict]:
    """Cited sections, or [] (abstain) when evidence is weak."""
    trace = rag_trace(index, incident_query(incident))
    return [{"source": r["source"], "section": r["title"]} for r in trace["results"]]
