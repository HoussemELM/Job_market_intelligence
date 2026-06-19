"""
app.py
─────────────────────────────────────────────────────────────────────────────
Single entry point for the Algerian IT Job Market pipeline.

Phases (in order):
  1. SCRAPE    – run every scraper, writes per-source files to data/raw/
  2. CLEAN     – data_cleaner.py normalizes each source, writes data/processed/*_clean.csv
  3. MERGE     – data_merger.py deduplicates and writes data/final/algeria_it_jobs_*.csv
  4. ENRICH    – extracts skills, wilaya, experience_years, role_type from text
                 (fills in fields when the structured columns are missing)
                 writes data/processed/jobs_enriched.parquet
  5. EDA       – executes notebooks/EDA_algerian_it_jobs.ipynb headlessly
                 (full case study runs against the enriched dataset)

Each phase can be skipped independently — useful when iterating on one part.

Usage examples
--------------
    # Full pipeline
    python app.py

    # Use existing scraped files; just (re)clean, enrich, run EDA
    python app.py --skip-scraping

    # Only the analytics half (assumes data/final/ already exists)
    python app.py --skip-scraping --skip-cleaning

    # Run only one phase
    python app.py --only enrich
    python app.py --only eda

    # Limit which scrapers run
    python app.py --sources emploitic ouedkniss

    # Don't execute the notebook (faster — useful while iterating on enrich.py)
    python app.py --skip-eda
"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
SCRIPTS_DIR = BASE_DIR / "scripts"
SCRAPERS_DIR = SCRIPTS_DIR / "scrapers"
PROCESSING_DIR = SCRIPTS_DIR / "processing"
NOTEBOOKS_DIR = BASE_DIR / "notebooks"
DATA_DIR = BASE_DIR / "data"

NOTEBOOK_PATH = NOTEBOOKS_DIR / "EDA_algerian_it_jobs.ipynb"
ENRICHED_PATH = DATA_DIR / "processed" / "jobs_enriched.parquet"

PHASES = ["scrape", "clean", "merge", "enrich", "eda"]

# Defaults overridden by CLI flags --scraper-timeout / --heartbeat
_SCRAPER_TIMEOUT_S = 1800
_HEARTBEAT_S = 30


# ─────────────────────────────────────────────────────────────────────────────
# Logging
# ─────────────────────────────────────────────────────────────────────────────

def _stamp() -> str:
    return datetime.now().strftime("%H:%M:%S")


def log(msg: str, level: str = "INFO") -> None:
    icon = {"INFO": "·", "RUN": ">", "OK": "✓", "WARN": "!", "ERROR": "x"}.get(level, "·")
    print(f"[{_stamp()}] {icon} {msg}", flush=True)


def banner(title: str) -> None:
    bar = "─" * 70
    print(f"\n{bar}\n  {title}\n{bar}", flush=True)


# ─────────────────────────────────────────────────────────────────────────────
# Subprocess helper — streams output, returns success bool
# ─────────────────────────────────────────────────────────────────────────────

def run_python(script_path: Path, label: str, *args: str,
               env_extra: dict | None = None,
               timeout_s: int | None = None,
               heartbeat_s: int | None = None) -> bool:
    """Run a Python script via subprocess.

    Output streams line-by-line to the parent's stdout, with a heartbeat
    printed every `heartbeat_s` seconds during periods of silence so the
    terminal never *looks* hung (Playwright-based scrapers can take 30-60s
    to launch Chromium before printing anything). Aborts after `timeout_s`
    seconds so a truly hung scraper doesn't lock the whole pipeline.
    """
    import threading

    if not script_path.exists():
        log(f"{label}: script not found at {script_path}", "WARN")
        return False
    timeout_s   = timeout_s   if timeout_s   is not None else _SCRAPER_TIMEOUT_S
    heartbeat_s = heartbeat_s if heartbeat_s is not None else _HEARTBEAT_S
    log(f"{label}: starting …  (heartbeat every {heartbeat_s}s, timeout {timeout_s}s)", "RUN")
    t0 = time.time()
    env = os.environ.copy()
    env["PYTHONUNBUFFERED"] = "1"
    # CRITICAL on Windows: child stdout/stderr default to cp1252, which can't
    # encode emojis (✅ ❌ 🔍 🔐 etc.) that several scrapers print. Forcing
    # UTF-8 makes those prints stream through instead of raising UnicodeEncodeError.
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUTF8"] = "1"
    if env_extra:
        env.update(env_extra)

    proc = subprocess.Popen(
        [sys.executable, "-u", str(script_path), *args],
        cwd=BASE_DIR, env=env,
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        bufsize=1, text=True,
        # On Windows, text=True defaults to cp1252 — it will CRASH when the
        # child emits emojis. Force utf-8 to match what the child writes;
        # errors="replace" prevents future encoding gotchas from killing us.
        encoding="utf-8", errors="replace",
    )

    # State shared between the heartbeat thread and the reader.
    state = {"last_output": time.time(), "done": False}

    def heartbeat():
        while not state["done"]:
            time.sleep(1)
            if state["done"]:
                break
            silent = time.time() - state["last_output"]
            elapsed = time.time() - t0
            if silent >= heartbeat_s:
                log(f"{label}: still running … {elapsed/60:.1f}m elapsed, "
                    f"{silent:.0f}s since last output", "INFO")
                state["last_output"] = time.time()  # reset so we print again in heartbeat_s

    hb = threading.Thread(target=heartbeat, daemon=True)
    hb.start()

    try:
        # Stream child stdout line-by-line as it arrives.
        for line in proc.stdout:
            state["last_output"] = time.time()
            sys.stdout.write(line)
            sys.stdout.flush()
            if time.time() - t0 > timeout_s:
                log(f"{label}: TIMEOUT after {timeout_s}s — terminating", "WARN")
                proc.terminate()
                break
        proc.wait(timeout=5)
    except KeyboardInterrupt:
        log(f"{label}: interrupted by user — terminating subprocess …", "WARN")
        proc.terminate()
        try: proc.wait(timeout=5)
        except subprocess.TimeoutExpired: proc.kill()
        raise
    finally:
        state["done"] = True

    elapsed = time.time() - t0
    if proc.returncode == 0:
        log(f"{label}: completed in {elapsed:.1f}s", "OK")
        return True
    log(f"{label}: exit {proc.returncode} after {elapsed:.1f}s", "WARN")
    return False


# ─────────────────────────────────────────────────────────────────────────────
# PHASE 1 — SCRAPE
# ─────────────────────────────────────────────────────────────────────────────

SCRAPERS = {
    "emploitic":  {"script": "scraping_emploitic.py",  "env": ["EMPLOITIC_EMAIL","EMPLOITIC_PASSWORD"]},
    "ouedkniss":  {"script": "scraping_ouedkniss.py",  "env": []},
    "rekrute":    {"script": "scraping_rekrute.py",    "env": []},
    "telegram":   {"script": "scraping_telegram.py",   "env": ["TELEGRAM_API_ID","TELEGRAM_API_HASH","TELEGRAM_PHONE"]},
    "trustme":    {"script": "scraping_trustme.py",    "env": []},
}


def _check_env(keys: list[str]) -> list[str]:
    """Returns the list of missing keys."""
    try:
        from dotenv import load_dotenv
        load_dotenv(BASE_DIR / ".env")
    except ImportError:
        pass
    return [k for k in keys if not os.getenv(k)]


def phase_scrape(selected: list[str] | None) -> dict[str, bool]:
    banner("Phase 1 — SCRAPE")
    targets = selected or list(SCRAPERS.keys())
    results: dict[str, bool] = {}
    for name in targets:
        cfg = SCRAPERS.get(name)
        if cfg is None:
            log(f"unknown scraper '{name}' — skipping", "WARN")
            results[name] = False
            continue
        missing = _check_env(cfg["env"])
        if missing:
            log(f"{name}: skipping — missing env vars: {', '.join(missing)}", "WARN")
            results[name] = False
            continue
        results[name] = run_python(SCRAPERS_DIR / cfg["script"], f"scraper:{name}")
    return results


# ─────────────────────────────────────────────────────────────────────────────
# PHASE 2 — CLEAN
# ─────────────────────────────────────────────────────────────────────────────

def phase_clean() -> bool:
    banner("Phase 2 — CLEAN  (data_cleaner.py)")
    return run_python(PROCESSING_DIR / "data_cleaner.py", "cleaner")


# ─────────────────────────────────────────────────────────────────────────────
# PHASE 3 — MERGE
# ─────────────────────────────────────────────────────────────────────────────

def phase_merge() -> bool:
    banner("Phase 3 — MERGE  (data_merger.py)")
    return run_python(PROCESSING_DIR / "data_merger.py", "merger")


# ─────────────────────────────────────────────────────────────────────────────
# PHASE 4 — ENRICH
# ─────────────────────────────────────────────────────────────────────────────

def phase_enrich() -> bool:
    banner("Phase 4 — ENRICH  (skills + wilaya + experience + role_type from text)")
    return run_python(PROCESSING_DIR / "enrich.py", "enricher")


# ─────────────────────────────────────────────────────────────────────────────
# PHASE 5 — EDA
# Execute the notebook headlessly using nbconvert's ExecutePreprocessor.
# We write the executed copy back to the same path, so the user opens it in
# Jupyter and immediately sees all charts and tables without re-running.
# Optionally also exports an HTML render they can email / submit.
# ─────────────────────────────────────────────────────────────────────────────

def phase_eda(export_html: bool = True) -> bool:
    banner("Phase 5 — EDA  (execute notebook against enriched dataset)")
    if not NOTEBOOK_PATH.exists():
        log(f"notebook not found at {NOTEBOOK_PATH}", "WARN")
        return False
    if not ENRICHED_PATH.exists():
        log(f"enriched dataset not at {ENRICHED_PATH} — the notebook will fall back to its in-cell extraction",
            "INFO")

    try:
        import nbformat
        from nbconvert.preprocessors import ExecutePreprocessor
    except ImportError:
        log("nbconvert/nbformat missing — run:  pip install nbconvert ipykernel nbformat", "ERROR")
        return False

    log("executing notebook (this typically takes 30–90s) …", "RUN")
    t0 = time.time()
    nb = nbformat.read(str(NOTEBOOK_PATH), as_version=4)
    ep = ExecutePreprocessor(timeout=600, kernel_name="python3")
    try:
        ep.preprocess(nb, {"metadata": {"path": str(NOTEBOOKS_DIR)}})
    except Exception as e:
        log(f"notebook execution failed: {e}", "ERROR")
        return False
    nbformat.write(nb, str(NOTEBOOK_PATH))
    log(f"notebook executed and saved with outputs embedded ({time.time()-t0:.1f}s)", "OK")

    if export_html:
        try:
            from nbconvert import HTMLExporter
            html_path = NOTEBOOK_PATH.with_suffix(".html")
            exporter = HTMLExporter()
            body, _ = exporter.from_notebook_node(nb)
            html_path.write_text(body, encoding="utf-8")
            log(f"also exported {html_path.name} ({html_path.stat().st_size//1024} KB)", "OK")
        except Exception as e:
            log(f"HTML export skipped: {e}", "WARN")
    return True


# ─────────────────────────────────────────────────────────────────────────────
# Final summary
# ─────────────────────────────────────────────────────────────────────────────

def print_summary(elapsed: float, phase_results: dict[str, bool | dict[str, bool]]) -> None:
    banner(f"PIPELINE SUMMARY  ({elapsed:.1f}s total)")
    for phase in PHASES:
        if phase not in phase_results:
            print(f"  - {phase:<8}  SKIPPED")
            continue
        result = phase_results[phase]
        if isinstance(result, dict):
            ok = sum(1 for v in result.values() if v)
            total = len(result)
            print(f"  - {phase:<8}  {ok}/{total} succeeded  ({result})")
        else:
            print(f"  - {phase:<8}  {'OK' if result else 'FAIL'}")
    # Show key output files
    print()
    for label, p in [
        ("raw dir         ", DATA_DIR / "raw"),
        ("processed dir   ", DATA_DIR / "processed"),
        ("final dir       ", DATA_DIR / "final"),
        ("enriched parquet", ENRICHED_PATH),
        ("EDA notebook    ", NOTEBOOK_PATH),
        ("EDA html        ", NOTEBOOK_PATH.with_suffix(".html")),
    ]:
        exists = "[OK]  " if p.exists() else "[--]  "
        print(f"  {exists}{label}  {p}")


# ─────────────────────────────────────────────────────────────────────────────
# Main
# ─────────────────────────────────────────────────────────────────────────────

def main() -> int:
    parser = argparse.ArgumentParser(
        description="Run the full Algerian IT Job Market pipeline end-to-end.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument("--skip-scraping", action="store_true", help="Don't run scrapers; use existing data/raw/")
    parser.add_argument("--skip-cleaning", action="store_true", help="Don't run data_cleaner.py")
    parser.add_argument("--skip-merging",  action="store_true", help="Don't run data_merger.py")
    parser.add_argument("--skip-enrich",   action="store_true", help="Don't run enrich.py")
    parser.add_argument("--skip-eda",      action="store_true", help="Don't execute the EDA notebook")
    parser.add_argument("--only", choices=PHASES, help="Run only this single phase, skip the rest")
    parser.add_argument("--sources", nargs="+", choices=list(SCRAPERS.keys()),
                        help="Limit Phase 1 to these scrapers")
    parser.add_argument("--no-html", action="store_true",
                        help="Don't export HTML when running the notebook (just .ipynb)")
    parser.add_argument("--scraper-timeout", type=int, default=1800,
                        help="Per-scraper timeout in seconds (default 1800 = 30 min)")
    parser.add_argument("--heartbeat", type=int, default=30,
                        help="Print 'still running' every N seconds of subprocess silence (default 30)")
    args = parser.parse_args()

    # Wire the CLI knobs into the global helper.
    global _SCRAPER_TIMEOUT_S, _HEARTBEAT_S
    _SCRAPER_TIMEOUT_S = args.scraper_timeout
    _HEARTBEAT_S = args.heartbeat

    # Resolve which phases to run
    if args.only:
        active = {args.only}
    else:
        active = set(PHASES)
        if args.skip_scraping: active.discard("scrape")
        if args.skip_cleaning: active.discard("clean")
        if args.skip_merging:  active.discard("merge")
        if args.skip_enrich:   active.discard("enrich")
        if args.skip_eda:      active.discard("eda")

    banner(f"Algeria IT Job Market — Pipeline")
    print(f"  Started      : {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"  Project root : {BASE_DIR}")
    print(f"  Phases to run: {', '.join(p for p in PHASES if p in active)}")

    t_start = time.time()
    results: dict = {}

    if "scrape" in active:
        results["scrape"] = phase_scrape(args.sources)
    if "clean" in active:
        results["clean"] = phase_clean()
    if "merge" in active:
        results["merge"] = phase_merge()
    if "enrich" in active:
        results["enrich"] = phase_enrich()
    if "eda" in active:
        results["eda"] = phase_eda(export_html=not args.no_html)

    print_summary(time.time() - t_start, results)

    def _ok(v) -> bool:
        if isinstance(v, dict):
            return any(v.values())
        return bool(v)
    any_failure = any(not _ok(v) for v in results.values())
    return 1 if any_failure else 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print("\n[interrupted by user]")
        sys.exit(130)
