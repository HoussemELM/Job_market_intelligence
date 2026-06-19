"""
Vector retriever with optional skill-aware pre-filtering.

Two-stage retrieval (when the query mentions a known skill):
    1. Pre-filter candidate chunks to those that mention the skill(s).
       Falls back to the full pool if the filtered pool is too small,
       so we never sacrifice recall on rare skills.
    2. Compute cosine similarity over the candidate pool and return top-k.

When the query mentions no known skill (e.g. "top hiring companies",
"remote share growth") the retriever behaves exactly like the original
dense-only version, so the change is strictly additive.
"""
from __future__ import annotations

import os
import pickle
from pathlib import Path

import numpy as np

from .skill_filter import filter_candidates

INDEX_DIR = Path(__file__).resolve().parent / "index"
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2")

_vectors: np.ndarray | None = None
_chunks: list[dict] | None = None
_model = None


def _load():
    global _vectors, _chunks, _model
    if _vectors is not None:
        return
    if not (INDEX_DIR / "vectors.npy").exists():
        raise FileNotFoundError(
            f"Index not built. Run: python -m services.chatbot.index_builder"
        )
    _vectors = np.load(INDEX_DIR / "vectors.npy")
    with open(INDEX_DIR / "chunks.pkl", "rb") as f:
        _chunks = pickle.load(f)
    try:
        from sentence_transformers import SentenceTransformer
        _model = SentenceTransformer(EMBEDDING_MODEL)
    except ImportError:
        _model = None


def retrieve(query: str, k: int = 8, *, use_skill_filter: bool = True) -> list[dict]:
    """Return the top-k chunks for a query sorted by cosine similarity.

    Args:
        query:             user question / search prompt.
        k:                 number of chunks to return.
        use_skill_filter:  if True (default), pre-filter the candidate
                           pool by skill mentions before similarity
                           scoring. Set False to compare against pure
                           dense retrieval (used by eval.py for A/B
                           reports).
    """
    try:
        _load()
    except FileNotFoundError:
        return []
    if _model is None or _vectors is None or _chunks is None:
        return []

    # Decide which chunks form the candidate pool, and remember their
    # original indices into _vectors so we can score them efficiently.
    if use_skill_filter:
        candidates, detected = filter_candidates(_chunks, query)
    else:
        candidates, detected = _chunks, set()

    if candidates is _chunks:
        # No restriction — score against the full normalised matrix.
        q_vec = _model.encode([query], normalize_embeddings=True)[0].astype(np.float32)
        scores = _vectors @ q_vec
        top_idx = np.argsort(-scores)[:k]
        out = []
        for i in top_idx:
            c = dict(_chunks[int(i)])
            c["score"] = float(scores[int(i)])
            if detected:
                c["matched_skills"] = sorted(detected)
            out.append(c)
        return out

    # Filtered pool: map back to vector indices, score that subset only.
    # Maintain a (chunk_id -> position) lookup once; for ~1.2k chunks
    # this is O(N) and runs in microseconds.
    id_to_idx = {c["id"]: i for i, c in enumerate(_chunks)}
    sub_idx = np.array(
        [id_to_idx[c["id"]] for c in candidates if c["id"] in id_to_idx],
        dtype=np.int64,
    )
    if sub_idx.size == 0:
        return []
    sub_vecs = _vectors[sub_idx]
    q_vec = _model.encode([query], normalize_embeddings=True)[0].astype(np.float32)
    scores = sub_vecs @ q_vec
    top_local = np.argsort(-scores)[:k]
    out = []
    for local in top_local:
        global_i = int(sub_idx[int(local)])
        c = dict(_chunks[global_i])
        c["score"] = float(scores[int(local)])
        c["matched_skills"] = sorted(detected)
        out.append(c)
    return out
