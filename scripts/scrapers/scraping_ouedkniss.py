"""
scraping_ouedkniss.py
─────────────────────────────────────────────────────────────
Playwright-based scraper for Ouedkniss.com — Emploi (jobs) section.
Targets Algerian IT job postings for 2025/2026.

Run:
    python scripts/scrapers/scraping_ouedkniss.py
"""

import asyncio
import json
import os
import re
import random
from datetime import datetime
from playwright.async_api import async_playwright, TimeoutError as PlaywrightTimeoutError

# ──────────────────────────────────────────────
# CONFIGURATION
# ──────────────────────────────────────────────

OUTPUT_FILE = os.path.join(
    os.path.dirname(__file__), "..", "..", "data", "raw", "ouedkniss_raw.json"
)

# IT-related search keywords (French, Arabic, English)
SEARCH_KEYWORDS = [
    "développeur", "informatique", "ingénieur informatique",
    "data", "intelligence artificielle", "devops", "réseau informatique",
    "cybersécurité", "web developer", "mobile developer",
    "flutter", "python", "javascript", "java", "react",
    "cloud computing", "administrateur système", "administrateur réseau",
    "مطور برمجيات", "مهندس شبكات", "أمن المعلومات", "إعلام آلي",
    "software engineer", "data engineer", "machine learning",
    "technicien informatique", "maintenance informatique",
]

BASE_URL = "https://www.ouedkniss.com"

MONTH_MAP_FR = {
    "janv": 1, "févr": 2, "mars": 3, "avr": 4,
    "mai": 5, "juin": 6, "juil": 7, "août": 8,
    "sept": 9, "oct": 10, "nov": 11, "déc": 12,
    "janvier": 1, "février": 2, "avril": 4, "juillet": 7,
    "septembre": 9, "octobre": 10, "novembre": 11, "décembre": 12,
}

MONTH_MAP_AR = {
    "يناير": 1, "فبراير": 2, "مارس": 3, "أبريل": 4,
    "مايو": 5, "يونيو": 6, "يوليو": 7, "أغسطس": 8,
    "سبتمبر": 9, "أكتوبر": 10, "نوفمبر": 11, "ديسمبر": 12,
    "جانفي": 1, "فيفري": 2, "أفريل": 4,
    "جوان": 6, "جويلية": 7, "أوت": 8,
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

async def micro_pause():
    await asyncio.sleep(random.uniform(0.4, 1.0))


async def short_pause():
    await asyncio.sleep(random.uniform(1.5, 3.5))


async def long_pause():
    delay = random.uniform(5.0, 10.0)
    print(f"  ⏳ Pausing {delay:.1f}s …")
    await asyncio.sleep(delay)


def parse_date(raw: str) -> str | None:
    """Try to parse a date string into YYYY-MM-DD. Returns None on failure."""
    if not raw:
        return None
    raw = raw.strip()

    # ISO format
    m = re.search(r"(\d{4})-(\d{2})-(\d{2})", raw)
    if m:
        return f"{m.group(1)}-{m.group(2)}-{m.group(3)}"

    # DD/MM/YYYY or DD-MM-YYYY
    m = re.search(r"(\d{1,2})[/-](\d{1,2})[/-](\d{4})", raw)
    if m:
        return f"{m.group(3)}-{int(m.group(2)):02d}-{int(m.group(1)):02d}"

    # French: "15 mars 2025"
    low = raw.lower()
    for fr_month, num in MONTH_MAP_FR.items():
        m = re.search(rf"(\d{{1,2}})\s+{re.escape(fr_month)}\.?\s+(\d{{4}})", low)
        if m:
            return f"{m.group(2)}-{num:02d}-{int(m.group(1)):02d}"

    # Arabic month names
    for ar_month, num in MONTH_MAP_AR.items():
        m = re.search(rf"(\d{{1,2}})\s+{re.escape(ar_month)}\s+(\d{{4}})", raw)
        if m:
            return f"{m.group(2)}-{num:02d}-{int(m.group(1)):02d}"

    return None


async def safe_text(locator, timeout: int = 5000) -> str | None:
    try:
        t = await locator.inner_text(timeout=timeout)
        return t.strip() or None
    except Exception:
        return None


async def safe_attr(locator, attr: str, timeout: int = 5000) -> str | None:
    try:
        v = await locator.get_attribute(attr, timeout=timeout)
        return v.strip() if v else None
    except Exception:
        return None


def extract_wilaya(text: str) -> str | None:
    """Extract wilaya from location text."""
    if not text:
        return None
    text_lower = text.lower()
    for w in ALGERIA_WILAYAS:
        if w.lower() in text_lower:
            return w
    parts = [p.strip() for p in re.split(r"[,،/]", text) if p.strip()]
    if parts:
        return parts[-1]
    return None

# ──────────────────────────────────────────────
# CARD SCRAPING
# ──────────────────────────────────────────────

async def scrape_listing_cards(page, seen_urls: set) -> list[dict]:
    """Collect all job cards on the current search page."""
    cards = []
    await asyncio.sleep(1.5)

    # Ouedkniss uses multiple possible card selectors
    CARD_SELECTORS = [
        ".ok-store-item",
        ".a-card",
        "article.ok-announce-item",
        ".announce-card",
        ".ok-ad-card",
        "[data-cy='announcement-card']",
        ".v-card.announcement",
    ]

    items = None
    for sel in CARD_SELECTORS:
        candidate = page.locator(sel)
        count = await candidate.count()
        if count > 0:
            items = candidate
            print(f"    📦 Using selector '{sel}' → {count} items")
            break

    if items is None:
        print("    ⚠️  No card selector matched.")
        return []

    count = await items.count()
    for i in range(count):
        try:
            item = items.nth(i)

            # URL
            link = item.locator("a").first
            href = await safe_attr(link, "href")
            if not href:
                continue
            url = href if href.startswith("http") else f"{BASE_URL}{href}"

            if url in seen_urls:
                continue
            seen_urls.add(url)

            # Title — try multiple selectors
            title = None
            for sel in ["h2", "h3", ".title", ".announce-title", "[class*='title']"]:
                title = await safe_text(item.locator(sel).first)
                if title:
                    break

            # Location
            location_text = None
            for sel in [".location", ".city", ".wilaya", "[class*='location']", "[class*='city']"]:
                location_text = await safe_text(item.locator(sel).first)
                if location_text:
                    break
            wilaya = extract_wilaya(location_text)

            # Date
            raw_date = await safe_text(item.locator("time, [class*='date']").first)
            posted_date = parse_date(raw_date)

            cards.append({
                "job_title":     title,
                "wilaya":        wilaya,
                "raw_location":  location_text,
                "posted_date":   posted_date,
                "url":           url,
            })

        except Exception as e:
            print(f"    ⚠️  Card error #{i}: {e}")

    return cards


# ──────────────────────────────────────────────
# DETAIL PAGE ENRICHMENT
# ──────────────────────────────────────────────

async def enrich_job(context, card: dict) -> dict:
    """Visit the job detail page and extract full description + metadata."""
    page = await context.new_page()
    extra = {
        "company":       None,
        "description":   None,
        "contract_type": None,
        "work_mode":     None,
        "source":        "https://www.ouedkniss.com",
        "scraped_date":  datetime.now().strftime("%Y-%m-%d"),
    }

    try:
        await page.goto(card["url"], wait_until="domcontentloaded", timeout=20000)
        await asyncio.sleep(1.5)

        # Description — try multiple selectors
        for sel in [
            ".description", ".announce-description",
            "[class*='desc']", "article p", ".content",
            ".ok-announce-detail-desc",
        ]:
            desc = await safe_text(page.locator(sel).first)
            if desc and len(desc) > 30:
                extra["description"] = desc[:4000]
                break

        # Company
        for sel in [
            ".store-name", ".company", "[class*='company']",
            ".seller-name", "[class*='seller']", ".ok-store-info h2",
        ]:
            company = await safe_text(page.locator(sel).first)
            if company:
                extra["company"] = company
                break

        # Wilaya from detail page (more accurate)
        if not card.get("wilaya"):
            for sel in [".location", ".wilaya", "[class*='location']", ".city"]:
                loc_text = await safe_text(page.locator(sel).first)
                if loc_text:
                    card["wilaya"] = extract_wilaya(loc_text)
                    break

        # Contract type from text
        full_text = (extra["description"] or "").upper()
        if re.search(r"\bCDI\b", full_text):
            extra["contract_type"] = "CDI"
        elif re.search(r"\bCDD\b", full_text):
            extra["contract_type"] = "CDD"
        elif re.search(r"\bFREELANCE\b", full_text):
            extra["contract_type"] = "Freelance"
        elif re.search(r"\bSTAGE\b|\bINTERN\b|\bSTAGIAIRE\b", full_text):
            extra["contract_type"] = "Stage"

        # Work mode
        if re.search(r"TÉLÉTRAVAIL|TELETRAVAIL|REMOTE|À DISTANCE", full_text):
            extra["work_mode"] = "remote"
        elif re.search(r"HYBRIDE|HYBRID", full_text):
            extra["work_mode"] = "hybrid"
        else:
            extra["work_mode"] = "onsite"

        # Date from detail page
        raw_date = await safe_text(page.locator("time, [class*='date']").first)
        parsed = parse_date(raw_date)
        if parsed and not card.get("posted_date"):
            card["posted_date"] = parsed

    except Exception as e:
        print(f"  ❌ Enrich error {card['url']}: {e}")
    finally:
        await page.close()

    return {**card, **extra}

# ──────────────────────────────────────────────
# MAIN SCRAPER
# ──────────────────────────────────────────────

async def scrape_ouedkniss():
    os.makedirs(os.path.dirname(OUTPUT_FILE), exist_ok=True)

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context(
            viewport={"width": 1280, "height": 800},
            locale="fr-FR",
            user_agent=(
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/122.0.0.0 Safari/537.36"
            ),
        )

        page = await context.new_page()
        all_jobs: list[dict] = []
        seen_urls: set[str] = set()

        try:
            for keyword in SEARCH_KEYWORDS:
                print(f"\n{'='*60}")
                print(f"🔍 Keyword: {keyword}")

                encoded = keyword.replace(" ", "+")
                search_url = f"{BASE_URL}/emploi?q={encoded}"

                try:
                    await page.goto(search_url, wait_until="domcontentloaded", timeout=20000)
                    await asyncio.sleep(2)
                except PlaywrightTimeoutError:
                    print(f"  ⚠️  Timeout loading {search_url}, skipping.")
                    continue

                # Paginate (up to 5 pages per keyword)
                for page_num in range(1, 6):
                    print(f"  📃 Page {page_num}")

                    if page_num > 1:
                        paged_url = f"{search_url}&page={page_num}"
                        try:
                            await page.goto(paged_url, wait_until="domcontentloaded", timeout=20000)
                        except PlaywrightTimeoutError:
                            print(f"    ⚠️  Page {page_num} timeout, stopping keyword.")
                            break

                    # Scroll to trigger lazy loading
                    for _ in range(4):
                        await page.mouse.wheel(0, random.randint(300, 700))
                        await micro_pause()

                    new_cards = await scrape_listing_cards(page, seen_urls)
                    print(f"    🃏 {len(new_cards)} new cards (total seen: {len(seen_urls)})")

                    if not new_cards:
                        break  # no more results for this keyword

                    for card in new_cards:
                        await short_pause()
                        job = await enrich_job(context, card)
                        all_jobs.append(job)
                        print(
                            f"      ✅ [{len(all_jobs)}] "
                            f"{job.get('job_title') or '?'} — "
                            f"{job.get('wilaya') or 'N/A'}"
                        )

                await long_pause()

        except Exception as e:
            print(f"\n❌ Fatal error: {e}")
        finally:
            await browser.close()

        # Save
        with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
            json.dump(all_jobs, f, indent=2, ensure_ascii=False)

        print(f"\n{'='*60}")
        print(f"💾 Saved {len(all_jobs)} jobs → {OUTPUT_FILE}")
        print(f"🔗 Unique URLs scraped: {len(seen_urls)}")


if __name__ == "__main__":
    asyncio.run(scrape_ouedkniss())
