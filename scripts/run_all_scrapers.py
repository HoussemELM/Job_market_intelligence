"""
run_all_scrapers.py
─────────────────────────────────────────────────────────────
Orchestrator that runs every scraper in sequence and prints a
final summary. Each scraper writes its own JSON file to data/raw/,
so a failure or interrupt in one scraper never wipes the others.

Run from the project root:
    python scripts/run_all_scrapers.py
Or pick specific sources:
    python scripts/run_all_scrapers.py emploitic ouedkniss

Implementation notes
────────────────────
- Uses a manual event loop (asyncio.new_event_loop + run_until_complete)
  instead of asyncio.run(). asyncio.run() installs the Python 3.12 Runner
  SIGINT handler, which has a known bad interaction with Playwright's
  subprocess startup on Windows: a single Ctrl+C (or even a phantom signal
  in some PowerShell setups) can be counted twice and raise KeyboardInterrupt
  during Playwright's __aenter__.
- Sets WindowsProactorEventLoopPolicy explicitly (required for Playwright
  on Windows; default in 3.8+, but we make it explicit for safety).
- Suppresses the cosmetic "Event loop is closed" RuntimeError that fires
  during interpreter shutdown — a known Python 3.12 + Playwright issue
  on Windows that does NOT affect the actual scrape output.
- A KeyboardInterrupt or CancelledError in one scraper is treated as an
  interruption for THAT scraper only; the orchestrator continues to the
  next scraper (unless --stop-on-interrupt is passed).
"""
from __future__ import annotations

import asyncio
import os
import sys
import time
import traceback
import warnings

# ─── Windows asyncio setup (must be before any other asyncio code) ────────
if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())
    # Cosmetic-only RuntimeError during interpreter shutdown
    warnings.filterwarnings("ignore", category=RuntimeWarning)

# Make "scripts" importable when running from project root
SCRIPTS_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, SCRIPTS_DIR)

from scrapers.scraping_emploitic import main as run_emploitic
from scrapers.scraping_ouedkniss import scrape_ouedkniss
from scrapers.scraping_rekrute import scrape_rekrute
from scrapers.scraping_telegram import scrape_telegram
from scrapers.scraping_trustme import scrape_trustme

# name → (callable, is_async)
SCRAPERS = {
    "emploitic": (run_emploitic,    True),
    "ouedkniss": (scrape_ouedkniss, True),
    "rekrute":   (scrape_rekrute,   False),
    "telegram":  (scrape_telegram,  True),
    "trustme":   (scrape_trustme,   True),
}

STOP_ON_INTERRUPT = "--stop-on-interrupt" in sys.argv


def _run_async(coro):
    """
    Drop-in replacement for asyncio.run() that avoids the Python 3.12 Runner
    SIGINT handler. Creates a fresh event loop per call so loop state from
    one scraper never leaks into the next.
    """
    loop = asyncio.new_event_loop()
    try:
        return loop.run_until_complete(coro)
    finally:
        try:
            # Cancel any tasks the scraper forgot to await
            pending = asyncio.all_tasks(loop)
            for t in pending:
                t.cancel()
            if pending:
                loop.run_until_complete(asyncio.gather(*pending, return_exceptions=True))
            loop.run_until_complete(loop.shutdown_asyncgens())
        except Exception:
            pass
        finally:
            asyncio.set_event_loop(None)
            loop.close()


def run_one(name: str) -> tuple[str, str, str]:
    """Run a single scraper. Returns (name, status, message).
    status ∈ {"ok", "interrupted", "failed"}."""
    fn, is_async = SCRAPERS[name]
    start = time.time()
    try:
        if is_async:
            result = _run_async(fn())
        else:
            result = fn()

        elapsed = time.time() - start
        # Scrapers may return a dict with a status field; surface it
        if isinstance(result, dict):
            sub_status = result.get("status", "ok")
            jobs = result.get("jobs")
            extra = f" · {jobs} jobs" if jobs is not None else ""
            return (name, sub_status, f"finished in {elapsed:.1f}s{extra}")
        return (name, "ok", f"finished in {elapsed:.1f}s")
    except (KeyboardInterrupt, asyncio.CancelledError):
        elapsed = time.time() - start
        return (name, "interrupted", f"stopped after {elapsed:.1f}s (Ctrl+C)")
    except Exception as e:
        traceback.print_exc()
        elapsed = time.time() - start
        return (name, "failed", f"after {elapsed:.1f}s: {e!r}")


def main():
    # Strip flags
    requested = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not requested:
        requested = list(SCRAPERS.keys())

    unknown = [r for r in requested if r not in SCRAPERS]
    if unknown:
        print(f"X Unknown scraper(s): {unknown}")
        print(f"  Valid options: {list(SCRAPERS.keys())}")
        sys.exit(1)

    results: list[tuple[str, str, str]] = []
    for name in requested:
        print(f"\n{'#'*60}\n# Running scraper: {name}\n{'#'*60}")
        result = run_one(name)
        results.append(result)

        if result[1] == "interrupted" and STOP_ON_INTERRUPT:
            print("\n[orchestrator] --stop-on-interrupt set, exiting")
            break

    # ── Final summary ─────────────────────────────────────────────────
    print(f"\n{'='*60}\nSUMMARY\n{'='*60}")
    for name, status, msg in results:
        icon = {"ok": "[OK]", "interrupted": "[--]", "failed": "[XX]"}.get(status, "[??]")
        print(f"  {icon} {name:<10} {status:<12} — {msg}")

    bad = [r for r in results if r[1] == "failed"]
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n[orchestrator] interrupted")
        sys.exit(130)
