"""Embedding retrieval over runbook chunks: TF-IDF vectors + SVD (LSA).

Why this design: no Ollama / sentence-transformers / torch is available in
this VM, and downloading a neural model would make the capstone demo depend
on network + hundreds of MB. TF-IDF + truncated SVD is a real embedding
method (latent semantic analysis): documents and queries become dense
vectors in a shared latent space, compared by cosine similarity. It runs
anywhere numpy runs, is deterministic, and keeps the same contract as a
future nomic-embed-text/Chroma swap: text in, vector out, cosine search.
Removing it leaves only keyword (BM25) retrieval, which misses paraphrases.

If numpy is unavailable the index degrades to sparse TF-IDF cosine, so the
pipeline never hard-fails on a missing dependency.
"""
import math
import re
from collections import Counter

TOKEN = re.compile(r"[a-z0-9]+")


def _tokens(text: str) -> list[str]:
    return TOKEN.findall(text.lower())


class TfidfSvdIndex:
    """Dense latent-semantic embeddings of runbook chunks."""

    def __init__(self, chunks: list[dict], dims: int = 32):
        self.chunks = chunks
        docs = [_tokens(c["text"]) for c in chunks]
        vocab = sorted({t for d in docs for t in d})
        self.vocab = {t: i for i, t in enumerate(vocab)}
        n = len(docs)
        df = Counter()
        for d in docs:
            df.update(set(d))
        self.idf = {t: math.log((n + 1) / (df[t] + 1)) + 1.0 for t in vocab}
        matrix = [self._tfidf(d) for d in docs]  # list of sparse dicts
        self.doc_vectors = self._project(matrix, dims)

    def _tfidf(self, tokens: list[str]) -> dict[int, float]:
        tf = Counter(tokens)
        vec = {self.vocab[t]: (1 + math.log(c)) * self.idf[t]
               for t, c in tf.items() if t in self.vocab}
        norm = math.sqrt(sum(v * v for v in vec.values())) or 1.0
        return {i: v / norm for i, v in vec.items()}

    def _project(self, matrix, dims):
        """Truncated SVD projection; falls back to sparse TF-IDF vectors."""
        try:
            import numpy as np
        except ImportError:
            self._basis = None
            return matrix
        dense = np.zeros((len(matrix), len(self.vocab)))
        for r, row in enumerate(matrix):
            for c, v in row.items():
                dense[r, c] = v
        # Economy SVD; keep top `dims` latent dimensions (or fewer if corpus small).
        _, _, vt = np.linalg.svd(dense, full_matrices=False)
        k = max(1, min(dims, vt.shape[0]))
        self._basis = vt[:k].T  # vocab x k
        projected = dense @ self._basis
        norms = np.linalg.norm(projected, axis=1, keepdims=True)
        norms[norms == 0] = 1.0
        return list(projected / norms)

    def embed(self, text: str):
        """Embed arbitrary text (e.g. an alarm query) into the same space."""
        sparse = self._tfidf(_tokens(text))
        if getattr(self, "_basis", None) is None:
            return sparse
        import numpy as np
        vec = np.zeros(len(self.vocab))
        for i, v in sparse.items():
            vec[i] = v
        projected = vec @ self._basis
        norm = np.linalg.norm(projected) or 1.0
        return projected / norm

    @staticmethod
    def _cosine(a, b) -> float:
        if isinstance(a, dict):  # sparse fallback
            return sum(v * b.get(i, 0.0) for i, v in a.items())
        return float(a @ b)  # both unit-normalised

    def search(self, query: str, top_k: int = 3) -> list[dict]:
        q = self.embed(query)
        scored = [{**c, "score": round(self._cosine(q, v), 4)}
                  for c, v in zip(self.chunks, self.doc_vectors)]
        return sorted(scored, key=lambda c: -c["score"])[:top_k]
