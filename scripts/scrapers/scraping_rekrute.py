"""
scraping_rekrute.py
─────────────────────────────────────────────────────────────
requests + BeautifulSoup scraper for rekrute.com — Algeria IT jobs.
No authentication required. Fetches server-rendered HTML.

Run:
    python scripts/scrapers/scraping_rekrute.py
"""

import json
import os
import re
import time
import random
from datetime import datetime

import requests
from bs4 import BeautifulSoup

# ──────────────────────────────────────────────
# CONFIGURATION
# ──────────────────────────────────────────────

OUTPUT_FILE = os.path.join(
    os.path.dirname(__file__), "..", "..", "data", "raw", "rekrute_raw.json"
)

BASE_URL = "https://www.rekrute.com"

# Rekrute Algeria IT — the Algeria-specific listing page is at
#   https://www.rekrute.com/offres-emploi-algerie.html
# Sector filter uses array param notation: sectorId[0]=24
# 24 = Informatique (IT). Pagination is ?p=<page>.
# Note: rekrute.com is primarily a Moroccan job board; its Algeria coverage
# is much smaller than emploitic/ouedkniss. This scraper grabs whatever is
# there and filters by IT keywords on the client side rather than spamming
# the server with redundant per-keyword searches.
ALGERIA_LISTING_PATH = "/offres-emploi-algerie.html"
IT_SECTOR_ID = "24"
# Keywords used for client-side relevance filtering on the description.
IT_KEYWORDS = [
    "développeur", "developer", "data", "informatique", "ingénieur",
    "devops", "cloud", "cybersécurité", "cybersecurity",
    "intelligence artificielle", "machine learning", "ai",
    "web", "mobile", "flutter", "python", "javascript", "java",
    "react", "system", "réseau", "network", "base de données",
    "database", "sql", "linux", "support technique",
]

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/122.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "fr-FR,fr;q=0.9,en;q=0.8",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
}

SESSION = requests.Session()
SESSION.headers.update(HEADERS)

# Date filter
MIN_YEAR = 2025
MAX_YEAR = 2026

MONTH_MAP_FR = {
    "janv": 1, "févr": 2, "mars": 3, "avr": 4,
    "mai": 5, "juin": 6, "juil": 7, "août": 8,
    "sept": 9, "oct": 10, "nov": 11, "déc": 12,
    "janvier": 1, "février": 2, "mars": 3, "avril": 4,
    "juillet": 7, "septembre": 9, "octobre": 10,
    "novembre": 11, "décembre": 12,
}

ALGERIA_WILAYAS = [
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
# HELPERS
# ──────────────────────────────────────────────

def short_pause():
    time.sleep(random.uniform(1.5, 3.5))


def long_pause():
    delay = random.uniform(5.0, 9.0)
    print(f"  ⏳ Pausing {delay:.1f}s …")
    time.sleep(delay)


def parse_date(raw: str) -> str | None:
    """Parse a date string to YYYY-MM-DD, return None on failure."""
    if not raw:
        return None
    raw = raw.strip()

    # ISO
    m = re.search(r"(\d{4})-(\d{2})-(\d{2})", raw)
    if m:
        return f"{m.group(1)}-{m.group(2)}-{m.group(3)}"

    # DD/MM/YYYY
    m = re.search(r"(\d{1,2})[/-](\d{1,2})[/-](\d{4})", raw)
    if m:
        return f"{m.group(3)}-{int(m.group(2)):02d}-{int(m.group(1)):02d}"

    # French: "15 mars 2025" or "15 mars. 2025"
    low = raw.lower()
    for fr_month, num in MONTH_MAP_FR.items():
        m = re.search(rf"(\d{{1,2}})\s+{re.escape(fr_month)}\.?\s+(\d{{4}})", low)
        if m:
            return f"{m.group(2)}-{num:02d}-{int(m.group(1)):02d}"

    return None


def is_in_date_range(date_str: str | None) -> bool:
    if not date_str:
        return True  # keep if unknown
    try:
        year = int(date_str[:4])
        return MIN_YEAR <= year <= MAX_YEAR
    except Exception:
        return True


def extract_wilaya(text: str) -> str | None:
    if not text:
        return None
    lower = text.lower()
    for w in ALGERIA_WILAYAS:
        if w.lower() in lower:
            return w
    return None


def clean_text(text: str | None) -> str | None:
    if not text:
        return None
    text = re.sub(r"\s+", " ", text).strip()
    return text or None

# ──────────────────────────────────────────────
# FETCH LISTING PAGE
# ──────────────────────────────────────────────

def fetch_listing(page: int = 1) -> list[dict]:
    """
    Fetch one page of the Algeria IT listing from rekrute.com and return
    a list of partial job records (title, company, location, date, url).
    Uses the dedicated Algeria endpoint + IT sector filter, so we don't
    need per-keyword requests.
    """
    # rekrute uses sectorId as a PHP array: ?sectorId%5B0%5D=24
    params = [
        ("sectorId[0]", IT_SECTOR_ID),
        ("p", str(page)),
    ]

    try:
        resp = SESSION.get(
            f"{BASE_URL}{ALGERIA_LISTING_PATH}",
            params=params,
            timeout=15,
        )
        resp.raise_for_status()
    except requests.RequestException as e:
        print(f"  ⚠️  Fetch error p{page}: {e}")
        return []

    soup = BeautifulSoup(resp.text, "html.parser")
    cards = soup.select(
        "li.post-id, article.offer-item, .job-item, "
        ".list-item.clearfix, li[id^='post-']"
    )

    if not cards:
        # Try broader selectors
        cards = soup.select("ul.listoffers li, .offers-list li, ul#listoffers li")

    jobs = []
    for card in cards:
        try:
            # Title + URL
            title_tag = card.select_one("h2 a, h3 a, .title a, a.titreJob")
            if not title_tag:
                continue
            title = clean_text(title_tag.get_text())
            href = title_tag.get("href", "")
            url = href if href.startswith("http") else f"{BASE_URL}{href}"

            # Company
            company_tag = card.select_one(".company, .recruiter, .nomEntreprise, span.company")
            company = clean_text(company_tag.get_text()) if company_tag else None

            # Location
            location_tag = card.select_one(".location, .ville, .city, span.location")
            location_text = clean_text(location_tag.get_text()) if location_tag else None
            wilaya = extract_wilaya(location_text)

            # Date
            date_tag = card.select_one("time, .date, .dateAnnonce, span.date")
            raw_date = clean_text(date_tag.get("datetime") or date_tag.get_text()) if date_tag else None
            posted_date = parse_date(raw_date)

            jobs.append({
                "job_title":   title,
                "company":     company,
                "wilaya":      wilaya,
                "posted_date": posted_date,
                "url":         url,
            })

        except Exception as e:
            print(f"    ⚠️  Card parse error: {e}")

    return jobs

# ──────────────────────────────────────────────
# FETCH JOB DETAIL PAGE
# ──────────────────────────────────────────────

def enrich_job(card: dict) -> dict:
    """Visit the detail page and extract full description + contract type."""
    extra = {
        "contract_type":   None,
        "experience_level": None,
        "work_mode":        None,
        "description":      None,
        "skills":           [],
        "source":           "https://www.rekrute.com",
        "scraped_date":     datetime.now().strftime("%Y-%m-%d"),
    }

    try:
        resp = SESSION.get(card["url"], timeout=15)
        resp.raise_for_status()
    except requests.RequestException as e:
        print(f"  ❌ Detail fetch error {card['url']}: {e}")
        return {**card, **extra}

    soup = BeautifulSoup(resp.text, "html.parser")

    # Description
    desc_tag = soup.select_one(
        ".offerDescription, .description, #description, "
        ".job-description, [class*='description']"
    )
    if desc_tag:
        extra["description"] = clean_text(desc_tag.get_text())[:4000]

    # Contract type
    full_text = (extra["description"] or "").upper()
    contract_tag = soup.select_one("[class*='contract'], .typeContrat, [class*='type']")
    if contract_tag:
        contract_text = contract_tag.get_text().upper()
        if "CDI" in contract_text:
            extra["contract_type"] = "CDI"
        elif "CDD" in contract_text:
            extra["contract_type"] = "CDD"
        elif "FREELANCE" in contract_text:
            extra["contract_type"] = "Freelance"
        elif "STAGE" in contract_text or "INTERN" in contract_text:
            extra["contract_type"] = "Stage"
    if not extra["contract_type"]:
        if re.search(r"\bCDI\b", full_text): extra["contract_type"] = "CDI"
        elif re.search(r"\bCDD\b", full_text): extra["contract_type"] = "CDD"
        elif re.search(r"\bFREELANCE\b", full_text): extra["contract_type"] = "Freelance"
        elif re.search(r"\bSTAGE\b|\bSTAGIAIRE\b", full_text): extra["contract_type"] = "Stage"

    # Experience level
    exp_tag = soup.select_one("[class*='experience'], .niveauEtude, .experience")
    if exp_tag:
        exp_text = clean_text(exp_tag.get_text()) or ""
        if re.search(r"junior|débutant|0.?2 ans", exp_text, re.I):
            extra["experience_level"] = "Junior"
        elif re.search(r"senior|confirmé|5\+", exp_text, re.I):
            extra["experience_level"] = "Senior"
        elif re.search(r"mid|intermédiaire|2.?5 ans", exp_text, re.I):
            extra["experience_level"] = "Mid"

    # Work mode
    if re.search(r"TÉLÉTRAVAIL|TELETRAVAIL|REMOTE|À DISTANCE", full_text):
        extra["work_mode"] = "remote"
    elif re.search(r"HYBRIDE|HYBRID", full_text):
        extra["work_mode"] = "hybrid"
    else:
        extra["work_mode"] = "onsite"

    # Date from detail if missing
    if not card.get("posted_date"):
        date_tag = soup.select_one("time, [class*='date'], .datePublication")
        if date_tag:
            raw = date_tag.get("datetime") or clean_text(date_tag.get_text())
            card["posted_date"] = parse_date(raw)

    return {**card, **extra}

# ──────────────────────────────────────────────
# MAIN
# ──────────────────────────────────────────────

def scrape_rekrute():
    os.makedirs(os.path.dirname(OUTPUT_FILE), exist_ok=True)
    all_jobs: list[dict] = []
    seen_urls: set[str] = set()

    print(f"\n{'='*60}")
    print(f"🔍 Fetching Algeria IT listings (sector {IT_SECTOR_ID})")

    for page_num in range(1, 21):  # up to 20 pages — rekrute pagination caps low for DZ
        print(f"  📃 Page {page_num}")
        cards = fetch_listing(page=page_num)
        print(f"    🃏 {len(cards)} cards returned")

        if not cards:
            break

        new_cards = [c for c in cards if c["url"] not in seen_urls]
        if not new_cards:
            print("    ⏩ All seen, stopping.")
            break

        for card in new_cards:
            seen_urls.add(card["url"])

            # Date filter — skip if outside range
            if not is_in_date_range(card.get("posted_date")):
                continue

            short_pause()
            job = enrich_job(card)

            if not is_in_date_range(job.get("posted_date")):
                continue

            # Client-side IT relevance filter on title + description
            blob = (
                (job.get("job_title") or "") + " " +
                (job.get("description") or "")
            ).lower()
            if not any(kw in blob for kw in IT_KEYWORDS):
                continue

            all_jobs.append(job)
            print(
                f"      ✅ [{len(all_jobs)}] "
                f"{job.get('job_title') or '?'} @ "
                f"{job.get('company') or '?'} "
                f"({job.get('wilaya') or 'N/A'})"
            )

        long_pause()

    # Save
    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(all_jobs, f, indent=2, ensure_ascii=False)

    print(f"\n{'='*60}")
    print(f"💾 Saved {len(all_jobs)} jobs → {OUTPUT_FILE}")


if __name__ == "__main__":
    scrape_rekrute()
