"""
Build the vector index for the RAG chatbot.

Indexes TWO kinds of chunks so the chatbot can answer both job-specific
questions and market-overview questions:

  1. "job"  — one chunk per posting from the source dataset, taken in
              priority order from:
                a) data/final/algeria_it_jobs_enriched.json   (LLM-filled, best)
                b) data/final/algeria_it_jobs_merged.json     (deduped, full)
                c) data/final/dashboard/jobs.json             (truncated to 500)
  2. "fact" — one chunk per aggregate JSON in data/final/dashboard/
              (kpi_summary, categories, skills, companies, locations,
              trends, insights). These are short summaries the LLM can
              cite for "how big is the market for X?" style questions.

Run:
    python -m backend.services.chatbot.index_builder

Embedding model: sentence-transformers/all-MiniLM-L6-v2 (~80 MB, runs on CPU
in a few minutes for 2k chunks). Set EMBEDDING_MODEL env var to override.
"""
from __future__ import annotations

import json
import os
import pickle
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Any

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
DATA_FINAL = ROOT / "data" / "final"
DASH       = DATA_FINAL / "dashboard"
INDEX_DIR  = ROOT / "backend" / "services" / "chatbot" / "index"
INDEX_DIR.mkdir(parents=True, exist_ok=True)

EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2")
MAX_CHUNK_CHARS = 1500   # cap each chunk so embeddings stay focused

# Source priority — first that exists wins
SRC_PATHS = [
    DATA_FINAL / "algeria_it_jobs_enriched.json",
    DATA_FINAL / "algeria_it_jobs_merged.json",
    DASH / "jobs.json",
]


@dataclass
class Chunk:
    id: str
    kind: str            # "job" | "fact"
    text: str
    source_url: str | None = None
    job_id: str | None = None
    title: str | None = None


def _read_json(path: Path) -> list[dict]:
    """Read a JSON file defensively (strip null-byte padding from the
    cowork mount; tolerate single-object and array shapes)."""
    raw = path.read_bytes().replace(b"\x00", b"").strip()
    if not raw:
        return []
    data = json.loads(raw.decode("utf-8"))
    if isinstance(data, dict):
        return [data]
    return data if isinstance(data, list) else []


def _choose_source() -> tuple[Path | None, list[dict]]:
    for p in SRC_PATHS:
        if not p.exists():
            continue
        try:
            data = _read_json(p)
            if data:
                return p, data
        except Exception as e:
            print(f"[index] couldn't read {p.name}: {e}")
    return None, []


def _job_to_chunk(j: dict, idx: int) -> Chunk:
    """Pack everything an LLM might want about ONE job into a single
    embedding chunk. The format is intentionally English-flavoured even
    when the underlying description is French — the embedding model is
    multilingual, but the retrieved CONTEXT becomes the LLM input later
    so keeping a structured English header helps the LLM cite cleanly."""
    # Normalize keys: the source files differ slightly (snake_case vs
    # camelCase from the dashboard aggregator).
    title    = j.get("job_title")   or j.get("title")       or ""
    company  = j.get("company")     or "—"
    wilaya   = j.get("wilaya")      or "—"
    city     = j.get("city")        or ""
    work     = j.get("work_mode")   or j.get("workMode")    or "—"
    contract = j.get("contract_type") or j.get("contract")  or "—"
    exp      = j.get("experience_level") or j.get("experience") or "—"
    exp_yrs  = j.get("experience_years") or j.get("experienceYears")
    sector   = j.get("sector")          or ""
    edu      = j.get("education_level") or ""
    skills   = j.get("skills") or []
    if isinstance(skills, str):
        skills = [s.strip() for s in skills.replace("|", ",").split(",") if s.strip()]
    description = j.get("raw_description") or j.get("description") or ""

    header_lines = [
        f"JOB: {title} @ {company}",
        f"Location: {wilaya}" + (f" ({city})" if city else ""),
        f"Work mode: {work} · Contract: {contract} · Experience: {exp}"
        + (f" ({exp_yrs}+ yrs)" if exp_yrs not in (None, "", "nan") else ""),
    ]
    if sector:
        header_lines.append(f"Sector: {sector}")
    if edu:
        header_lines.append(f"Education: {edu}")
    if skills:
        header_lines.append(f"Skills: {', '.join(str(s) for s in skills[:15])}")
    header = "\n".join(header_lines)

    body = str(description)[: MAX_CHUNK_CHARS - len(header)]
    text = header + "\n\nDescription:\n" + body

    return Chunk(
        id=f"job:{j.get('job_id') or j.get('id') or idx}",
        kind="job",
        text=text,
        source_url=j.get("url"),
        job_id=j.get("job_id") or j.get("id"),
        title=title,
    )


def load_chunks(verbose: bool = True) -> list[Chunk]:
    chunks: list[Chunk] = []

    # 1) Job chunks from the best available source
    src_path, jobs = _choose_source()
    if src_path and jobs:
        if verbose:
            print(f"[index] loaded {len(jobs):,} jobs from {src_path.name}")
        for i, j in enumerate(jobs):
            # Skip empty descriptions — they're noise in vector space and
            # the LLM has nothing useful to read from them.
            desc = j.get("raw_description") or j.get("description") or ""
            if not str(desc).strip():
                continue
            chunks.append(_job_to_chunk(j, i))
        if verbose:
            print(f"[index]   -> {sum(1 for c in chunks if c.kind=='job')} job chunks "
                  "(rows with no description skipped)")
    elif verbose:
        print("[index] WARNING: no source dataset found, building fact-only index")

    # 2) Insights — narrative finding cards
    ins_path = DASH / "insights.json"
    if ins_path.exists():
        for c in _read_json(ins_path):
            chunks.append(
                Chunk(
                    id=f"fact:{c.get('id') or len(chunks)}",
                    kind="fact",
                    text=f"INSIGHT — {c.get('title','')}: {c.get('body','')}",
                    title=c.get("title"),
                )
            )

    # 3) Aggregate JSONs as compact fact cards (one chunk per file)
    AGG_DOCS = {
        "kpi_summary": "Overall KPI summary of the Algerian IT job market",
        "categories":  "Distribution of jobs across the 10 IT categories",
        "skills":      "Top in-demand technical skills and their growth rate",
        "companies":   "Top hiring companies by posting count",
        "locations":   "Top hiring wilayas (provinces) by posting count",
        "trends":      "Monthly hiring trend (last 18 months)",
        "heatmap":     "Category × Wilaya heatmap of demand intensity",
    }
    for name, label in AGG_DOCS.items():
        path = DASH / f"{name}.json"
        if not path.exists():
            continue
        body = path.read_text(encoding="utf-8")[:MAX_CHUNK_CHARS]
        chunks.append(
            Chunk(
                id=f"agg:{name}",
                kind="fact",
                text=f"AGGREGATE — {label}.\nData: {body}",
                title=label,
            )
        )

    if verbose:
        n_job  = sum(1 for c in chunks if c.kind == "job")
        n_fact = sum(1 for c in chunks if c.kind == "fact")
        print(f"[index] total chunks: {len(chunks)}  (job={n_job}, fact={n_fact})")
    return chunks


def build_and_save(verbose: bool = True) -> None:
    try:
        from sentence_transformers import SentenceTransformer
    except ImportError as e:
        raise SystemExit(
            "Install sentence-transformers first:\n"
            "    pip install sentence-transformers"
        ) from e

    chunks = load_chunks(verbose=verbose)
    if not chunks:
        raise SystemExit("[index] no chunks to embed. Re-run merge_clean / aggregator first.")

    if verbose:
        print(f"[index] embedding {len(chunks)} chunks with {EMBEDDING_MODEL} ...")
    model = SentenceTransformer(EMBEDDING_MODEL)
    vectors = model.encode(
        [c.text for c in chunks],
        batch_size=32,
        show_progress_bar=verbose,
        normalize_embeddings=True,
    )
    np.save(INDEX_DIR / "vectors.npy", vectors.astype(np.float32))
    with open(INDEX_DIR / "chunks.pkl", "wb") as f:
        pickle.dump([asdict(c) for c in chunks], f)
    (INDEX_DIR / "manifest.json").write_text(
        json.dumps(
            {
                "model":  EMBEDDING_MODEL,
                "dim":    int(vectors.shape[1]),
                "count":  int(vectors.shape[0]),
                "by_kind": {
                    "job":  sum(1 for c in chunks if c.kind == "job"),
                    "fact": sum(1 for c in chunks if c.kind == "fact"),
                },
            },
            indent=2,
        )
    )
    if verbose:
        print(f"[index] wrote {INDEX_DIR}")


if __name__ == "__main__":
    build_and_save()
