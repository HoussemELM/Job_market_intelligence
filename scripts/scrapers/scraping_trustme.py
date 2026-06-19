"""
scraping_trustme.py
─────────────────────────────────────────────────────────────
Playwright-based scraper for trustme.work — an Algeria-focused
IT job platform. Logs in with email/password and harvests every
visible job/mission posting.

The site is a React + MUI single-page app, so the most reliable
path is to intercept the JSON XHR responses that populate the
listings. We do that AND fall back to DOM scraping in case the
API shape changes.

Prerequisites:
    1. An account on https://www.trustme.work (sign up for free)
    2. Credentials in the project's .env file:
           TRUSTME_EMAIL=your@email.com
           TRUSTME_PASSWORD=yourpassword
    3. pip install -r requirements.txt
    4. playwright install chromium

Run:
    python scripts/scrapers/scraping_trustme.py

If the run finds 0 jobs, set HEADLESS=False (already the default
here) and watch what happens in the browser; then refine the
selectors / URL paths in the CONFIG section below.
"""

import asyncio
import json
import os
import random
import re
from datetime import datetime

from dotenv import load_dotenv
from playwright.async_api import async_playwright, TimeoutError as PlaywrightTimeoutError

# ──────────────────────────────────────────────
# CONFIG
# ──────────────────────────────────────────────

load_dotenv(
    dotenv_path=os.path.join(os.path.dirname(__file__), "..", "..", ".env")
)

TRUSTME_EMAIL    = os.getenv("TRUSTME_EMAIL", "")
TRUSTME_PASSWORD = os.getenv("TRUSTME_PASSWORD", "")

BASE_URL  = "https://www.trustme.work"
LOGIN_URL = f"{BASE_URL}/login"

# Where to start looking for jobs after login. The homepage has a search
# bar so it is likely the listing; if not, the scraper sniffs nav links.
LISTING_URL_CANDIDATES = [
    f"{BASE_URL}/",
    f"{BASE_URL}/search",
    f"{BASE_URL}/missions",
    f"{BASE_URL}/jobs",
    f"{BASE_URL}/opportunites",
]

OUTPUT_FILE = os.path.join(
    os.path.dirname(__file__), "..", "..", "data", "raw", "trustme_raw.json"
)

HEADLESS = False  # set True once you trust the run

# Substrings in XHR URLs that look like job-listing endpoints.
JOB_API_HINTS = (
    "mission", "missions", "job", "jobs", "offer", "offers",
    "opportunit", "search", "matching", "candidate",
)

# 58 Algerian wilayas — used for client-side wilaya detection on raw text.
ALGERIA_WILAYAS = [
    # 01–48 (1984 organisation territoriale)
    "Adrar", "Chlef", "Laghouat", "Oum El Bouaghi", "Batna", "Béjaïa",
    "Biskra", "Béchar", "Blida", "Bouira", "Tamanrasset", "Tébessa",
    "Tlemcen", "Tiaret", "Tizi Ouzou", "Alger", "Djelfa", "Jijel",
    "Sétif", "Saïda", "Skikda", "Sidi Bel Abbès", "Annaba", "Guelma",
    "Constantine", "Médéa", "Mostaganem", "M'Sila", "Mascara", "Ouargla",
    "Oran", "El Bayadh", "Illizi", "Bordj Bou Arréridj", "Boumerdès",
    "El Tarf", "Tindouf", "Tissemsilt", "El Oued", "Khenchela",
    "Souk Ahras", "Tipaza", "Mila", "Aïn Defla", "Naâma",
    "Aïn Témouchent", "Ghardaïa", "Relizane",
    # 49–58 (promoted from wilayas déléguées by 2021 decree)
    "Timimoun", "Bordj Badji Mokhtar", "Ouled Djellal", "Béni Abbès",
    "In Salah", "In Guezzam", "Touggourt", "Djanet", "El M'Ghair",
    "El Meniaa",
]

# ──────────────────────────────────────────────
# TIMING + SAFETY HELPERS
# ──────────────────────────────────────────────

async def micro_pause():
    await asyncio.sleep(random.uniform(0.3, 0.9))


async def short_pause():
    await asyncio.sleep(random.uniform(1.5, 3.5))


async def safe_text(locator, timeout: int = 4000):
    try:
        t = await locator.inner_text(timeout=timeout)
        return t.strip() or None
    except Exception:
        return None


async def safe_attr(locator, attr: str, timeout: int = 4000):
    try:
        v = await locator.get_attribute(attr, timeout=timeout)
        return v.strip() if v else None
    except Exception:
        return None


# ──────────────────────────────────────────────
# FIELD NORMALIZATION
# ──────────────────────────────────────────────

def detect_work_mode(text: str | None) -> str | None:
    if not text:
        return None
    low = str(text).lower()
    if re.search(r"hybrid|hybride", low):
        return "hybrid"
    if re.search(r"remote|télétravail|teletravail|à distance|a distance|full.?remote", low):
        return "remote"
    if re.search(r"on.?site|sur site|présentiel|presentiel", low):
        return "onsite"
    return None


def detect_wilaya(text: str | None) -> str | None:
    if not text:
        return None
    low = str(text).lower()
    for w in ALGERIA_WILAYAS:
        if w.lower() in low:
            return w
    return None


def detect_contract(text: str | None) -> str | None:
    if not text:
        return None
    up = str(text).upper()
    if re.search(r"\bCDI\b", up):                     return "CDI"
    if re.search(r"\bCDD\b", up):                     return "CDD"
    if re.search(r"FREELANCE",  up):                  return "Freelance"
    if re.search(r"STAGE|STAGIAIRE|INTERN", up):      return "Stage"
    if re.search(r"ALTERNANCE|APPRENTI", up):         return "Alternance"
    if re.search(r"PART.?TIME|TEMPS PARTIEL", up):    return "Part-time"
    return None


def flatten_strings(obj, depth: int = 0) -> str:
    """Walk a JSON-like value and concat all string leaves — for keyword sniffing."""
    if depth > 6 or obj is None:
        return ""
    if isinstance(obj, str):
        return obj
    if isinstance(obj, (int, float, bool)):
        return ""
    if isinstance(obj, list):
        return " ".join(flatten_strings(x, depth + 1) for x in obj)
    if isinstance(obj, dict):
        return " ".join(flatten_strings(v, depth + 1) for v in obj.values())
    return ""


# ──────────────────────────────────────────────
# LOGIN
# ──────────────────────────────────────────────

async def login(page, email: str, password: str) -> bool:
    """Fill the email/password form documented in the user-provided HTML."""
    print(f"🔐 Logging in to {LOGIN_URL} as {email}...")
    try:
        await page.goto(LOGIN_URL, wait_until="domcontentloaded", timeout=20000)
        await page.wait_for_selector("input#connexion-mail", timeout=15000)
    except PlaywrightTimeoutError:
        print("❌ Could not reach the login page within 15s")
        return False

    await page.fill("input#connexion-mail", email)
    await micro_pause()
    await page.fill("input#connexion-password", password)
    await micro_pause()

    # Submit button id="connexion-button"
    await page.click("button#connexion-button")

    # Successful login means we're redirected off /login. Give it a generous
    # window because some auth flows do a couple of redirects.
    try:
        await page.wait_for_url(lambda url: "/login" not in url, timeout=20000)
        print(f"✅ Login successful — now at {page.url}")
        return True
    except PlaywrightTimeoutError:
        # Surface the visible error message if MUI shows one.
        err = await safe_text(page.locator(".ge--MuiAlert-message").first)
        print(f"❌ Login appears to have failed (still on /login). "
              f"Visible alert: {err!r}")
        return False


# ──────────────────────────────────────────────
# LISTING URL DISCOVERY
# ──────────────────────────────────────────────

async def find_listing_url(page) -> str:
    """Inspect the nav after login to find a likely jobs-listing link."""
    keywords = ("mission", "job", "offer", "opportunit", "search", "matching")
    try:
        anchors = await page.locator("a").all()
    except Exception:
        anchors = []

    seen = set()
    for a in anchors:
        href = await safe_attr(a, "href")
        if not href or href in seen:
            continue
        seen.add(href)
        low = href.lower()
        if any(k in low for k in keywords):
            full = href if href.startswith("http") else BASE_URL.rstrip("/") + "/" + href.lstrip("/")
            text = await safe_text(a)
            print(f"  🔗 nav candidate: {full}  (text: {text!r})")
            return full
    print("  ↪ no obvious nav link found, falling back to homepage")
    return BASE_URL


# ──────────────────────────────────────────────
# XHR INTERCEPTION
# ──────────────────────────────────────────────

class JobCatcher:
    """Collect JSON payloads from XHR responses that look like job APIs."""

    def __init__(self):
        self.jobs: list[dict] = []
        self.endpoints_seen: set[str] = set()

    def looks_like_job_url(self, url: str) -> bool:
        u = url.lower()
        return any(h in u for h in JOB_API_HINTS)

    async def handle(self, response):
        try:
            ctype = response.headers.get("content-type", "")
            if "application/json" not in ctype.lower():
                return
            if not self.looks_like_job_url(response.url):
                return

            data = await response.json()
            short = response.url.split("?")[0]
            extracted: list[dict] = []

            if isinstance(data, list):
                extracted = [x for x in data if isinstance(x, dict)]
            elif isinstance(data, dict):
                # Try common collection keys
                for key in ("data", "results", "hits", "items", "missions",
                            "jobs", "offers", "opportunities", "list", "rows"):
                    val = data.get(key)
                    if isinstance(val, list) and val and isinstance(val[0], dict):
                        extracted = val
                        break
                if not extracted:
                    # Maybe the dict IS one job
                    if any(k in data for k in ("title", "name", "job_title", "id")):
                        extracted = [data]

            if extracted:
                self.jobs.extend(extracted)
                if short not in self.endpoints_seen:
                    self.endpoints_seen.add(short)
                    print(f"  📡 captured {len(extracted):>3} jobs from {short}")
        except Exception:
            # Never let a bad response kill the page event loop
            pass


# ──────────────────────────────────────────────
# DOM SCRAPING FALLBACK
# ──────────────────────────────────────────────

CARD_SELECTORS = [
    '[data-testid*="job"]',
    '[data-testid*="mission"]',
    '[data-cy*="job"]',
    '[data-cy*="mission"]',
    '[data-cy*="offer"]',
    '.ge--MuiCard-root',
    '.MuiCard-root',
    'article',
    '[role="article"]',
    '[class*="job-card"]',
    '[class*="mission-card"]',
    '[class*="offer-card"]',
]


async def scrape_dom_cards(page) -> list[dict]:
    """Heuristic DOM scrape — picks the first selector that finds >3 cards."""
    chosen, cards = None, []
    for sel in CARD_SELECTORS:
        loc = page.locator(sel)
        try:
            n = await loc.count()
        except Exception:
            continue
        if n >= 3:
            chosen = sel
            cards = await loc.all()
            break

    if not chosen:
        print("  ⚠ DOM fallback: no selector matched >=3 cards")
        return []
    print(f"  🃏 DOM fallback: found {len(cards)} cards via '{chosen}'")

    results = []
    for card in cards:
        try:
            title = (
                await safe_text(card.locator("h1, h2, h3, h4, h5").first)
                or await safe_text(card.locator("[class*='title']").first)
                or await safe_text(card.locator("[class*='Title']").first)
            )
            description = (
                await safe_text(card.locator("p").first)
                or await safe_text(card.locator("[class*='description']").first)
            )
            href = await safe_attr(card.locator("a").first, "href")
            url = (
                href if (href and href.startswith("http"))
                else (BASE_URL.rstrip("/") + "/" + href.lstrip("/")) if href
                else None
            )
            if not title and not description:
                continue
            results.append({
                "title":       title,
                "description": description,
                "url":         url,
            })
        except Exception:
            pass
    return results


# ──────────────────────────────────────────────
# JOB-LEVEL NORMALIZATION
# ──────────────────────────────────────────────

def normalize_job(raw: dict) -> dict:
    """Pull common fields out of whatever shape the API/DOM returned.

    All field names are tried in priority order — if you can see in
    trustme.work's API shape that a field uses a different name, add it
    to the relevant `first()` chain.
    """
    def first(*keys):
        for k in keys:
            if isinstance(raw, dict) and raw.get(k) not in (None, "", [], {}):
                return raw[k]
        return None

    title = first("job_title", "title", "name", "label", "intitule")
    description = first(
        "description", "content", "details", "long_description", "mission",
    )
    company = first(
        "company", "company_name", "employer", "entreprise", "organization",
    )
    if isinstance(company, dict):
        company = company.get("name") or company.get("label") or str(company)

    raw_url = first("url", "link", "permalink", "slug")
    job_id  = first("id", "uuid", "_id")
    if raw_url:
        url = raw_url if str(raw_url).startswith("http") else BASE_URL.rstrip("/") + "/" + str(raw_url).lstrip("/")
    elif job_id:
        # Best-guess shape — adjust if you see a different path on the site
        url = f"{BASE_URL}/mission/{job_id}"
    else:
        url = None

    # Date — try several common timestamp keys
    posted = first(
        "created_at", "createdAt", "published_at", "publishedAt",
        "date", "posted_at", "postedAt", "creation_date",
    )
    posted_date = None
    if posted:
        s = str(posted)
        m = re.search(r"\d{4}-\d{2}-\d{2}", s)
        if m:
            posted_date = m.group(0)

    # For wilaya / work-mode / contract: search the entire blob, since
    # this info may be in any nested field on a React app.
    blob = flatten_strings(raw)

    return {
        "job_title":     title,
        "company":       company,
        "description":   description,
        "wilaya":        detect_wilaya(blob),
        "work_mode":     detect_work_mode(blob),
        "contract_type": detect_contract(blob),
        "posted_date":   posted_date,
        "url":           url,
        "source":        "https://www.trustme.work",
        "scraped_date":  datetime.now().strftime("%Y-%m-%d"),
    }


# ──────────────────────────────────────────────
# MAIN SCRAPER
# ──────────────────────────────────────────────

async def scrape_trustme():
    if not TRUSTME_EMAIL or not TRUSTME_PASSWORD:
        raise ValueError(
            "Missing credentials. Set TRUSTME_EMAIL and TRUSTME_PASSWORD "
            "in the project's .env file."
        )

    os.makedirs(os.path.dirname(OUTPUT_FILE), exist_ok=True)
    catcher = JobCatcher()

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=HEADLESS)
        context = await browser.new_context(
            viewport={"width": 1366, "height": 900},
            locale="fr-FR",
            user_agent=(
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/122.0.0.0 Safari/537.36"
            ),
        )
        page = await context.new_page()

        # Listen for JSON responses BEFORE we navigate anywhere
        page.on("response", catcher.handle)

        # ── 1. Login ────────────────────────────
        if not await login(page, TRUSTME_EMAIL, TRUSTME_PASSWORD):
            await browser.close()
            return []

        # ── 2. Find / visit listing ─────────────
        await short_pause()
        listing_url = await find_listing_url(page)
        print(f"\n📂 Loading listing: {listing_url}")
        try:
            await page.goto(listing_url, wait_until="networkidle", timeout=20000)
        except PlaywrightTimeoutError:
            print("  ⚠ networkidle timed out — continuing anyway")
        await asyncio.sleep(2)

        # ── 3. Trigger infinite-scroll / lazy-load ──
        print("📜 Scrolling to load more jobs...")
        last_height = 0
        for step in range(30):
            cur = await page.evaluate("document.body.scrollHeight")
            if cur == last_height:
                print(f"  ↘ no more growth after {step} scroll steps")
                break
            await page.evaluate("window.scrollTo(0, document.body.scrollHeight);")
            await asyncio.sleep(random.uniform(1.2, 2.4))
            last_height = cur

        # Give late XHRs a moment to land
        await asyncio.sleep(3)

        # ── 4. DOM fallback ─────────────────────
        dom_jobs = await scrape_dom_cards(page)

        # ── 5. Try the explicit candidate URLs in case homepage wasn't it ──
        if not catcher.jobs and not dom_jobs:
            print("\n🔁 No jobs yet — trying explicit listing-URL candidates")
            for url in LISTING_URL_CANDIDATES:
                if url == listing_url:
                    continue
                print(f"  ➜ {url}")
                try:
                    await page.goto(url, wait_until="networkidle", timeout=15000)
                except PlaywrightTimeoutError:
                    continue
                await asyncio.sleep(2)
                # Quick scroll
                for _ in range(8):
                    await page.evaluate("window.scrollTo(0, document.body.scrollHeight);")
                    await asyncio.sleep(1.0)
                if catcher.jobs:
                    break
                more = await scrape_dom_cards(page)
                if more:
                    dom_jobs.extend(more)
                    break

        await browser.close()

    # ── 6. Merge & dedupe ───────────────────────
    print(f"\n📊 Sources: {len(catcher.jobs)} via XHR, {len(dom_jobs)} via DOM")
    all_raw: list[dict] = list(catcher.jobs) + dom_jobs

    normalized: list[dict] = []
    seen: set[str] = set()
    for raw in all_raw:
        norm = normalize_job(raw)
        key = norm.get("url") or norm.get("job_title")
        if not key or key in seen:
            continue
        seen.add(key)
        normalized.append(norm)

    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(normalized, f, indent=2, ensure_ascii=False)

    print(f"\n💾 Saved {len(normalized)} unique jobs → {OUTPUT_FILE}")
    print(f"🔗 XHR endpoints captured ({len(catcher.endpoints_seen)}):")
    for ep in sorted(catcher.endpoints_seen):
        print(f"    {ep}")
    return normalized


# ──────────────────────────────────────────────
# ENTRY POINT
# ──────────────────────────────────────────────

if __name__ == "__main__":
    asyncio.run(scrape_trustme())
