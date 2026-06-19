"""
Quantitative evaluation harness for the Algerian IT jobs RAG chatbot.

Closes the gap flagged in the report (§8.4 B): *"the RAG generator has
been evaluated qualitatively but not against a labeled question-answer
benchmark."* This script runs the benchmark in ``eval_data/benchmark.json``
through the retriever and (optionally) the generator, then reports:

  - retrieval@k for every k in {1, 3, 5, 8}
  - mean top-1 cosine similarity score
  - keyword recall on the generated answer
  - per-category breakdown (so you can defend "the chatbot handles
    skills questions well but struggles with cross-category questions"
    rather than waving at a single aggregate number)

Run:
    cd backend
    python -m services.chatbot.eval                     # full eval
    python -m services.chatbot.eval --retrieval-only    # skip the LLM
    python -m services.chatbot.eval --no-skill-filter   # A/B baseline
    python -m services.chatbot.eval --limit 10          # smoke test
    python -m services.chatbot.eval --out eval_report.json
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from collections import defaultdict
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
BENCHMARK_PATH = HERE / "eval_data" / "benchmark.json"
DEFAULT_OUT_PATH = HERE / "eval_data" / "last_report.json"


def _load_benchmark() -> list[dict]:
    raw = BENCHMARK_PATH.read_bytes().replace(b"\x00", b"").strip()
    data = json.loads(raw.decode("utf-8"))
    return data["questions"]


# ─── Metrics ────────────────────────────────────────────────────────────────

def retrieval_hits(expected_chunks: list[str], retrieved_ids: list[str]) -> bool:
    """True if ANY expected substring appears in ANY retrieved chunk id.

    Empty ``expected_chunks`` means the question is open-ended (no
    canonical source); we treat such questions as automatic passes for
    retrieval and only score them on keyword recall.
    """
    if not expected_chunks:
        return True
    for expected in expected_chunks:
        for rid in retrieved_ids:
            if expected in rid:
                return True
    return False


def keyword_recall(expected: list[str], answer: str) -> tuple[int, int]:
    """Return (hits, total). Skips automatic 1.0 when expected is empty."""
    if not expected:
        return (0, 0)
    a = (answer or "").lower()
    hits = sum(1 for kw in expected if kw.lower() in a)
    return (hits, len(expected))


# ─── Main ───────────────────────────────────────────────────────────────────

def run(
    k: int = 5,
    backend: str | None = None,
    limit: int | None = None,
    retrieval_only: bool = False,
    use_skill_filter: bool = True,
    out_path: Path | None = None,
    verbose: bool = True,
) -> dict[str, Any]:
    # Local import so this module can be invoked even when the venv is
    # missing optional deps (e.g. sentence-transformers).
    sys.path.insert(0, str(HERE.parents[1]))  # backend/
    from services.chatbot import retriever as rtr  # noqa: E402
    from services.chatbot import generator as gen  # noqa: E402

    if backend:
        import os
        os.environ["LLM_BACKEND"] = backend

    questions = _load_benchmark()
    if limit:
        questions = questions[:limit]

    ks_to_report = sorted({1, 3, 5, 8, max(1, k)})
    per_q_records: list[dict] = []
    per_cat: dict[str, list[dict]] = defaultdict(list)

    for q in questions:
        t0 = time.perf_counter()
        try:
            top = rtr.retrieve(q["question"], k=max(ks_to_report),
                               use_skill_filter=use_skill_filter)
        except Exception as e:
            print(f"[eval] retrieval error on {q['id']}: {e}", file=sys.stderr)
            top = []
        retrieval_ms = (time.perf_counter() - t0) * 1000

        retrieved_ids = [c.get("id", "") for c in top]
        top1_score = top[0].get("score", 0.0) if top else 0.0
        matched_skills = top[0].get("matched_skills", []) if top else []

        record: dict[str, Any] = {
            "id": q["id"],
            "category": q["category"],
            "question": q["question"],
            "matched_skills": matched_skills,
            "retrieval_ms": round(retrieval_ms, 1),
            "top1_score": round(top1_score, 4),
            "retrieved_ids_k5": retrieved_ids[:5],
        }
        for kk in ks_to_report:
            record[f"hit@{kk}"] = retrieval_hits(q["expected_chunks"], retrieved_ids[:kk])

        if not retrieval_only:
            t0 = time.perf_counter()
            try:
                answer = gen.generate(q["question"], top[:k], history=None)
            except Exception as e:
                answer = f"[generator error: {type(e).__name__}: {e}]"
            gen_ms = (time.perf_counter() - t0) * 1000
            kw_hits, kw_total = keyword_recall(q["expected_keywords"], answer)
            record["gen_ms"] = round(gen_ms, 1)
            record["answer"] = answer
            record["kw_hits"] = kw_hits
            record["kw_total"] = kw_total
            record["kw_recall"] = round(kw_hits / kw_total, 4) if kw_total else None

        per_q_records.append(record)
        per_cat[q["category"]].append(record)

        if verbose:
            badge = "OK " if record[f"hit@{k}"] else "MISS"
            kw_str = ""
            if not retrieval_only and record.get("kw_total"):
                kw_str = f" | kw {record['kw_hits']}/{record['kw_total']}"
            print(f"  [{badge}] {q['id']:>4s} {q['category']:>10s} "
                  f"top1={top1_score:.3f}{kw_str}  '{q['question'][:60]}'")

    # ─── Aggregate ──────────────────────────────────────────────────────────
    n = len(per_q_records)
    summary: dict[str, Any] = {
        "n_questions": n,
        "k_eval": k,
        "use_skill_filter": use_skill_filter,
        "backend": backend,
        "retrieval_only": retrieval_only,
        "mean_top1_score": round(
            sum(r["top1_score"] for r in per_q_records) / max(1, n), 4
        ),
        "mean_retrieval_ms": round(
            sum(r["retrieval_ms"] for r in per_q_records) / max(1, n), 1
        ),
    }
    for kk in ks_to_report:
        hits = sum(1 for r in per_q_records if r[f"hit@{kk}"])
        summary[f"retrieval@{kk}"] = round(hits / max(1, n), 4)

    if not retrieval_only:
        with_kw = [r for r in per_q_records if r.get("kw_total")]
        if with_kw:
            summary["mean_keyword_recall"] = round(
                sum(r["kw_recall"] for r in with_kw) / len(with_kw), 4
            )
            summary["mean_gen_ms"] = round(
                sum(r["gen_ms"] for r in per_q_records if "gen_ms" in r) / n, 1
            )

    # Per-category breakdown
    by_cat = {}
    for cat, recs in per_cat.items():
        m = len(recs)
        cat_summary = {
            "n": m,
            f"retrieval@{k}": round(sum(1 for r in recs if r[f"hit@{k}"]) / m, 4),
            "mean_top1_score": round(sum(r["top1_score"] for r in recs) / m, 4),
        }
        if not retrieval_only:
            with_kw = [r for r in recs if r.get("kw_total")]
            if with_kw:
                cat_summary["mean_keyword_recall"] = round(
                    sum(r["kw_recall"] for r in with_kw) / len(with_kw), 4
                )
        by_cat[cat] = cat_summary
    summary["by_category"] = by_cat

    if verbose:
        print()
        print("──── Summary ─────────────────────────────────────────")
        print(f"  questions evaluated   : {n}")
        print(f"  skill filter          : {'on' if use_skill_filter else 'off'}")
        for kk in ks_to_report:
            print(f"  retrieval@{kk:<3d}        : {summary[f'retrieval@{kk}']*100:5.1f}%")
        print(f"  mean top-1 cosine     : {summary['mean_top1_score']:.4f}")
        print(f"  mean retrieval time   : {summary['mean_retrieval_ms']:.1f} ms")
        if not retrieval_only and "mean_keyword_recall" in summary:
            print(f"  mean keyword recall   : {summary['mean_keyword_recall']*100:5.1f}%")
            print(f"  mean generation time  : {summary['mean_gen_ms']:.0f} ms")
        print()
        print("  Per-category retrieval@{k}:".format(k=k))
        for cat in sorted(by_cat):
            s = by_cat[cat]
            kw = f" | kw {s.get('mean_keyword_recall', 0)*100:.0f}%" if 'mean_keyword_recall' in s else ""
            print(f"    {cat:>10s} (n={s['n']:>2d})  "
                  f"hit@{k}={s[f'retrieval@{k}']*100:5.1f}%  "
                  f"top1={s['mean_top1_score']:.3f}{kw}")

    out = {"summary": summary, "records": per_q_records}
    out_p = out_path or DEFAULT_OUT_PATH
    out_p.parent.mkdir(parents=True, exist_ok=True)
    out_p.write_text(json.dumps(out, indent=2, ensure_ascii=False))
    if verbose:
        print(f"\nFull report written to {out_p}")
    return out


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    p.add_argument("--k", type=int, default=5, help="Top-k for the headline metric (default 5).")
    p.add_argument("--backend", default=None, help="Override LLM_BACKEND (ollama|anthropic|openai|rule).")
    p.add_argument("--limit", type=int, default=None, help="Only run the first N questions (smoke test).")
    p.add_argument("--retrieval-only", action="store_true",
                   help="Skip the LLM generation step (fast, no Ollama needed).")
    p.add_argument("--no-skill-filter", action="store_true",
                   help="Disable skill-aware pre-filtering — baseline dense-only retrieval.")
    p.add_argument("--out", type=Path, default=None,
                   help="Path to write the JSON report (default: eval_data/last_report.json).")
    args = p.parse_args()

    run(
        k=args.k,
        backend=args.backend,
        limit=args.limit,
        retrieval_only=args.retrieval_only,
        use_skill_filter=not args.no_skill_filter,
        out_path=args.out,
    )


if __name__ == "__main__":
    main()
