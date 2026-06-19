"""
nlp_enrich.py
─────────────────────────────────────────────────────────────────────────────
LLM-driven enrichment of the merged dataset.

For every row that has a description, ask a local Ollama LLM (qwen2.5:7b
by default) to extract structured information, then FILL ONLY THE NULL
FIELDS in the original record. Existing values are NEVER overwritten.
If a description is missing/empty, the row's nulls are left as-is.

Target fields (all already declared in merge_clean.SCHEMA):
    company, wilaya, city, work_mode, contract_type,
    experience_level, experience_years,
    education_level, sector, skills (list)

Run
    # quick smoke test on 30 rows
    python scripts/processing/nlp_enrich.py --limit 30

    # full run, ~2k rows, with resume from checkpoint
    python scripts/processing/nlp_enrich.py --resume

    # different model / host
    python scripts/processing/nlp_enrich.py --model llama3.1:8b --host http://localhost:11434

Output
    data/final/algeria_it_jobs_enriched.json   (skills stays as a JSON array)
    data/final/algeria_it_jobs_enriched.csv    (skills becomes "a|b|c" for Excel)

Checkpoint
    data/processed/nlp_enrich_checkpoint.json  (every 25 rows + at the end)
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import time
from pathlib import Path
from typing import Any, Optional

# ─────────────────────────────────────────────────────────────────────────────
# PATHS
# ─────────────────────────────────────────────────────────────────────────────

BASE_DIR        = Path(__file__).resolve().parents[2]
DEFAULT_INPUT   = BASE_DIR / "data" / "final" / "algeria_it_jobs_merged.json"
DEFAULT_OUTPUT  = BASE_DIR / "data" / "final" / "algeria_it_jobs_enriched.json"
CHECKPOINT_PATH = BASE_DIR / "data" / "processed" / "nlp_enrich_checkpoint.json"

# ─────────────────────────────────────────────────────────────────────────────
# OLLAMA — soft dep
# ─────────────────────────────────────────────────────────────────────────────

try:
    import ollama
    _OLLAMA_LIB_AVAILABLE = True
except Exception:
    _OLLAMA_LIB_AVAILABLE = False


def ollama_available(host: str, model: str) -> bool:
    """Probe the local Ollama daemon. True iff the server is reachable AND
    the requested model has been pulled."""
    if not _OLLAMA_LIB_AVAILABLE:
        return False
    try:
        client = ollama.Client(host=host)
        info = client.list()
        names = [m.get("model", m.get("name", "")) for m in info.get("models", [])]
        return any(model in n for n in names)
    except Exception:
        return False


# ─────────────────────────────────────────────────────────────────────────────
# PROMPT
# ─────────────────────────────────────────────────────────────────────────────

# IMPORTANT prompt design choices:
#   * One single JSON object output, no prose / markdown / fences.
#   * Skills is a STRING ARRAY (canonical names where possible: Python, React, etc.).
#   * Use null (not empty strings) when a field cannot be confidently extracted.
#   * Work_mode is a closed enum to avoid noisy values.
#   * Wilaya/city use exact spellings to make downstream normalization trivial.

ENRICH_PROMPT = """You are extracting structured information from a job posting.

Output ONE JSON object and NOTHING else. No prose, no markdown, no code fences.

Schema (use null when not stated or unclear):
{{
  "company":           string | null,
  "wilaya":            string | null,    // Algerian province e.g. "Alger", "Oran", "Setif", "Tizi Ouzou"
  "city":              string | null,    // commune/sub-city (e.g. "Hydra", "Bab Ezzouar")
  "work_mode":         "onsite" | "remote" | "hybrid" | null,
  "contract_type":     "CDI" | "CDD" | "Stage" | "Freelance" | "Internship" | "Apprenticeship" | null,
  "experience_level":  "Junior" | "Mid" | "Senior" | "Lead" | null,
  "experience_years":  integer | null,   // lower bound of years required
  "education_level":   string | null,    // e.g. "Bac+3", "Bac+5", "Master", "Engineer", "PhD"
  "sector":            string | null,    // e.g. "IT", "Telecom", "Banking", "Oil & Gas", "Consulting"
  "skills":            [string]          // hard technical skills (languages, frameworks, tools).
                                         // Use canonical names: Python, JavaScript, React, Docker, SQL, AWS, etc.
                                         // Return [] (empty array) if none are mentioned.
}}

Rules:
- Only what is EXPLICITLY in the text. Do not invent.
- Internship / Stage / Stagiaire → experience_level = "Junior", contract_type = "Stage", experience_years = 0.
- "Confirmé" / "Senior" / "Expérimenté" → experience_level = "Senior".
- "Débutant" / "Junior" / "Sans expérience" → experience_level = "Junior", experience_years = 0.
- "Télétravail" / "à distance" / "remote" → work_mode = "remote".
- "Hybride" / "mixte" → work_mode = "hybrid".
- Skills must be technical (Python, AWS, etc.), NOT soft skills.

JOB POSTING (truncated to first 2000 chars):
\"\"\"
{snippet}
\"\"\""""


def llm_extract(text: str, *, host: str, model: str, timeout_s: int = 180) -> tuple[dict, Optional[str]]:
    """Call Ollama. Returns (parsed_json_dict, error_message_or_None).

    The error message is None on success, a short string describing the
    failure mode otherwise. Empty dict + error means the row keeps its nulls.
    """
    if not _OLLAMA_LIB_AVAILABLE:
        return {}, "ollama package not installed"
    snippet = (text or "")[:2000]
    if len(snippet.strip()) < 30:
        return {}, "description too short"
    try:
        # timeout_s caps a single HTTP request so the script can't hang silently
        # if the daemon stalls on a particularly bad prompt.
        client = ollama.Client(host=host, timeout=timeout_s)
        resp = client.generate(
            model=model,
            prompt=ENRICH_PROMPT.format(snippet=snippet),
            format="json",            # qwen2.5 supports structured-JSON mode
            options={"temperature": 0.0, "num_predict": 400},
            stream=False,
        )
        raw = (resp.get("response") or "").strip()
        # Defensive: strip code fences if the model adds them anyway.
        raw = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw, flags=re.M).strip()
        return json.loads(raw), None
    except json.JSONDecodeError as e:
        return {}, f"bad JSON from model: {e}"
    except Exception as e:
        return {}, f"{type(e).__name__}: {e}"

def warmup(host: str, model: str, verbose: bool = True) -> bool:
    """Pre-load the model into memory so the first real call is fast and
    the user gets explicit feedback. Returns False on failure."""
    if verbose:
        print(f"[enrich] warming up {model} (loads ~5GB into RAM on the first run, "
              f"may take 30-90s)...", flush=True)
    t0 = time.time()
    # Tiny prompt — we just want the model loaded, not real output.
    _, err = llm_extract("Say OK in JSON.", host=host, model=model, timeout_s=300)
    elapsed = time.time() - t0
    if err and "JSON" not in err:
        # Connection / timeout errors — bad. A bad-JSON error is fine,
        # it just means the model answered something we couldn't parse.
        if verbose:
            print(f"[enrich] WARMUP FAILED after {elapsed:.1f}s: {err}", flush=True)
        return False
    if verbose:
        print(f"[enrich] warmup done in {elapsed:.1f}s. Starting main loop.", flush=True)
    return True



# ─────────────────────────────────────────────────────────────────────────────
# FIELD-LEVEL MERGING
# ─────────────────────────────────────────────────────────────────────────────

# Fields we'll try to enrich (must align with merge_clean.SCHEMA).
TARGET_FIELDS = [
    "company", "wilaya", "city", "work_mode", "contract_type",
    "experience_level", "experience_years",
    "education_level", "sector", "skills",
]

# Values that count as "empty" — we'll overwrite these from the LLM output.
EMPTY_TOKENS = (None, "", "unknown", "Unknown", "UNKNOWN", "N/A", "n/a", "None", "null")


def _is_empty(v: Any) -> bool:
    if v in EMPTY_TOKENS:
        return True
    if isinstance(v, list) and len(v) == 0:
        return True
    if isinstance(v, float):
        # pandas may load missing numerics as NaN
        try:
            import math
            return math.isnan(v)
        except Exception:
            return False
    return False


def _coerce_int(v: Any) -> Optional[int]:
    if v is None: return None
    try:
        return int(float(v))
    except (TypeError, ValueError):
        return None


def merge_llm_into_record(record: dict, llm: dict) -> tuple[dict, list[str]]:
    """Return (updated_record, list_of_fields_filled). Never overwrites
    a non-empty existing value."""
    updated = dict(record)  # shallow copy is fine — we only set scalars / lists
    filled: list[str] = []

    for f in TARGET_FIELDS:
        current = updated.get(f)
        if not _is_empty(current):
            continue                              # keep existing value
        new = llm.get(f)
        if new in (None, ""):
            continue                              # nothing to fill from LLM

        # Per-field coercion / normalization
        if f == "experience_years":
            new = _coerce_int(new)
            if new is None:
                continue
        elif f == "skills":
            if not isinstance(new, list):
                continue
            new = [str(s).strip() for s in new if str(s).strip()]
            if not new:
                continue
        else:
            # Strings — strip and skip if blank
            new = str(new).strip()
            if not new or new.lower() in ("null", "none", "n/a", "unknown"):
                continue

        updated[f] = new
        filled.append(f)

    return updated, filled


# ─────────────────────────────────────────────────────────────────────────────
# I/O
# ─────────────────────────────────────────────────────────────────────────────

def load_input(path: Path) -> list[dict]:
    """Read the merged dataset, stripping any NULL-byte padding from the
    cowork mount. Accepts either a JSON list or one-record-per-line JSONL."""
    raw = path.read_bytes()
    cleaned = raw.replace(b"\x00", b"").strip()
    if not cleaned:
        return []
    text = cleaned.decode("utf-8")
    # Try array first
    try:
        data = json.loads(text)
        return data if isinstance(data, list) else [data]
    except json.JSONDecodeError:
        pass
    # Fall back to JSONL
    out = []
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            out.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return out


def save_json(rows: list[dict], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(rows, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )


def save_csv(rows: list[dict], path: Path) -> None:
    """Write a CSV alongside the JSON output. `skills` becomes "a|b|c" so
    Excel doesn't choke on the list syntax."""
    import csv
    if not rows:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    # Stable column order: original SCHEMA from merge_clean, plus any new fields
    try:
        from scripts.processing.merge_clean import SCHEMA  # type: ignore
        cols = [c for c in SCHEMA if c in rows[0]]
        # append any new keys not in SCHEMA (rare)
        cols += [k for k in rows[0].keys() if k not in cols]
    except Exception:
        cols = list(rows[0].keys())

    def _flatten(v):
        if isinstance(v, list):
            return "|".join(str(x) for x in v)
        return "" if v is None else v

    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow({c: _flatten(r.get(c)) for c in cols})


def load_checkpoint(path: Path) -> tuple[list[dict], set[str]]:
    """Return (already_enriched_rows, set_of_job_ids_completed)."""
    if not path.exists():
        return [], set()
    try:
        rows = load_input(path)
        ids = {r.get("job_id") for r in rows if r.get("job_id")}
        return rows, ids
    except Exception:
        return [], set()


# ─────────────────────────────────────────────────────────────────────────────
# MAIN LOOP
# ─────────────────────────────────────────────────────────────────────────────

def enrich(rows: list[dict], *, host: str, model: str,
           limit: Optional[int] = None,
           checkpoint_path: Path = CHECKPOINT_PATH,
           checkpoint_every: int = 25,
           resume: bool = False,
           verbose: bool = True) -> list[dict]:
    """Run the enrichment loop. Returns ALL rows (enriched + untouched)."""
    # Resume support
    already_rows, done_ids = ([], set())
    if resume:
        already_rows, done_ids = load_checkpoint(checkpoint_path)
        if verbose and done_ids:
            print(f"[resume] {len(done_ids)} rows loaded from checkpoint")

    if limit is not None:
        # Pick the first `limit` rows that have a usable description.
        # We process the FIRST N candidates so the test sample is reproducible.
        picked, candidates = [], []
        for r in rows:
            if (r.get("raw_description") or "").strip():
                candidates.append(r)
            if len(candidates) >= limit:
                break
        targets = candidates
        # Everything not in targets (and not already done) is just passed through.
        passthrough = [r for r in rows if r not in targets]
    else:
        targets = [r for r in rows if (r.get("raw_description") or "").strip()]
        passthrough = [r for r in rows if not (r.get("raw_description") or "").strip()]

    if verbose:
        print(f"[enrich] {len(targets)} rows have a description and will be sent to the LLM")
        print(f"[enrich] {len(passthrough)} rows have no description and will be left untouched")

    out_rows = list(already_rows)
    fill_stats: dict[str, int] = {f: 0 for f in TARGET_FIELDS}
    t0 = time.time()
    n_calls = 0

    n_errors = 0
    for idx, r in enumerate(targets, start=1):
        jid = r.get("job_id")
        if jid and jid in done_ids:
            continue
        text = (r.get("job_title") or "") + "\n\n" + (r.get("raw_description") or "")
        call_t0 = time.time()
        llm, err = llm_extract(text, host=host, model=model)
        call_s = time.time() - call_t0
        n_calls += 1
        if llm:
            updated, filled = merge_llm_into_record(r, llm)
            for f in filled:
                fill_stats[f] += 1
            out_rows.append(updated)
            status = f"+{len(filled)} fields" if filled else "no new fields"
        else:
            # LLM unavailable / failed — keep the row as-is
            out_rows.append(dict(r))
            n_errors += 1
            status = f"SKIP ({err})" if err else "SKIP"

        if verbose:
            title = (r.get("job_title") or "?")[:42]
            print(f"  [{idx:>4}/{len(targets)}] {call_s:5.1f}s  "
                  f"{title:<42s}  -> {status}", flush=True)

        # Periodic checkpoint
        if checkpoint_every and idx % checkpoint_every == 0:
            save_json(out_rows, checkpoint_path)
            if verbose:
                elapsed = time.time() - t0
                avg = elapsed / max(n_calls, 1)
                remaining = (len(targets) - idx) * avg
                print(f"     -- checkpoint @ row {idx} | avg {avg:.1f}s/call | "
                      f"~{remaining/60:.1f}min remaining | errors so far: {n_errors}",
                      flush=True)

    # Final checkpoint
    save_json(out_rows, checkpoint_path)

    if verbose:
        print()
        print(f"[enrich] done. {n_calls} LLM calls in {time.time()-t0:.1f}s.")
        print("[enrich] fields filled:")
        for k, v in fill_stats.items():
            print(f"   {k:18s} {v}")

    # Concatenate passthrough rows so the final dataset is complete.
    return out_rows + passthrough


# ─────────────────────────────────────────────────────────────────────────────
# CLI
# ─────────────────────────────────────────────────────────────────────────────

def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="LLM-enrich the merged Algeria IT jobs dataset.")
    ap.add_argument("--input",  type=Path, default=DEFAULT_INPUT,  help=f"Input JSON (default: {DEFAULT_INPUT})")
    ap.add_argument("--output", type=Path, default=DEFAULT_OUTPUT, help=f"Output JSON (default: {DEFAULT_OUTPUT})")
    ap.add_argument("--model",  default="qwen2.5:7b",              help="Ollama model tag")
    ap.add_argument("--host",   default="http://localhost:11434",  help="Ollama daemon URL")
    ap.add_argument("--limit",  type=int, default=None,            help="Process at most N rows that have a description")
    ap.add_argument("--resume", action="store_true",               help="Resume from the checkpoint, skipping rows already enriched")
    ap.add_argument("--checkpoint-every", type=int, default=25,    help="Save checkpoint every N rows (0 = never)")
    args = ap.parse_args(argv)

    print(f"[enrich] input : {args.input}")
    print(f"[enrich] output: {args.output}")
    print(f"[enrich] model : {args.model}")
    print(f"[enrich] host  : {args.host}")

    # Probe Ollama
    if not ollama_available(args.host, args.model):
        if not _OLLAMA_LIB_AVAILABLE:
            print("[enrich] ERROR: `ollama` Python package not installed. Run: pip install ollama", file=sys.stderr)
        else:
            print(f"[enrich] ERROR: Ollama daemon not reachable at {args.host}, or model {args.model!r} not pulled.", file=sys.stderr)
            print(f"[enrich] Tip:   `ollama serve`   and   `ollama pull {args.model}`", file=sys.stderr)
        return 2

    rows = load_input(args.input)
    print(f"[enrich] loaded {len(rows)} records from {args.input.name}")
    if not rows:
        print("[enrich] nothing to do.", file=sys.stderr)
        return 1

    if not warmup(args.host, args.model):
        print("[enrich] aborting — could not warm up the model.", file=sys.stderr)
        return 3

    enriched = enrich(
        rows,
        host=args.host, model=args.model,
        limit=args.limit,
        checkpoint_every=args.checkpoint_every,
        resume=args.resume,
    )

    save_json(enriched, args.output)
    save_csv(enriched, args.output.with_suffix(".csv"))
    print(f"[enrich] wrote {len(enriched)} records to {args.output}")
    print(f"[enrich] wrote CSV to                 {args.output.with_suffix('.csv')}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
