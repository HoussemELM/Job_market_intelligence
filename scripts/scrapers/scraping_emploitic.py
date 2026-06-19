"""
Emploitic scraper — collects IT job postings from emploitic.com.

Strategy
────────
1. For each search keyword, navigate to /offres-d-emploi?search=KEYWORD&page=N
2. Read total pages from the pagination block and iterate them.
3. For each job card in the list, extract the detail URL.
4. On the detail page, the PRIMARY source of truth is the
   <script type="application/ld+json"> block — it contains the full
   structured posting (title, description HTML, dates, organisation,
   experience and education requirements, jobLocation). Stable, no flaky
   CSS classes. We fall back to data-testid selectors only if JSON-LD is
   missing.

Reads credentials from project-root .env:
    EMPLOITIC_EMAIL=...
    EMPLOITIC_PASSWORD=...

Useful env overrides:
    EMPLOITIC_HEADLESS=true            # run without a visible browser
    EMPLOITIC_MAX_PAGES=3              # cap pages per keyword (0 = no cap)
    EMPLOITIC_MAX_PER_POSITION=30      # cap jobs per keyword (0 = no cap)
    EMPLOITIC_POSITIONS_LIMIT=3        # limit number of search keywords

Outputs:
    data/raw/emploitic_jobs.json       # one record per job, see schema below
    data/raw/emploitic_seen.json       # url checkpoint for resume
    data/raw/.emploitic_state/         # persistent Playwright session

Per-job schema (output)
───────────────────────
{
  "job_id":          "emp_<sha256-12 of url>",
  "job_title":       str,
  "company":         str,
  "wilaya":          str,             # primary wilaya from jobLocation
  "city":            str | None,      # if more granular than wilaya
  "work_mode":       "onsite"|"remote"|"hybrid",
  "contract_type":   str | "unknown",
  "experience_level":str | "unknown",
  "education_level": str | "unknown",
  "sector":          str | None,
  "skills":          [str, ...],      # regex-extracted from description
  "description":     str,             # plain text
  "description_html":str,              # raw HTML
  "logo_url":        str | None,
  "source":          "emploitic",
  "url":             str,
  "posted_date":     "YYYY-MM-DD",
  "end_date":        "YYYY-MM-DD" | None,
  "scraped_at":      ISO-8601 timestamp,
  "keyword":         str,             # the search term that surfaced it
}
"""
from __future__ import annotations

import asyncio
import hashlib
import json
import os
import random
import re
import sys
import traceback
import warnings
from datetime import datetime
from html import unescape
from pathlib import Path
from typing import Any
from urllib.parse import quote, urlencode

# ─── Windows asyncio setup ─────────────────────────────────────────────────
if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())
    warnings.filterwarnings("ignore", category=RuntimeWarning)

try:
    from dotenv import load_dotenv  # type: ignore
except ImportError:
    def load_dotenv(path=None):
        if path and Path(path).exists():
            for line in Path(path).read_text(encoding="utf-8").splitlines():
                if "=" in line and not line.strip().startswith("#"):
                    k, _, v = line.partition("=")
                    os.environ.setdefault(k.strip(), v.strip())
            return True
        return False

from playwright.async_api import (
    BrowserContext,
    Page,
    TimeoutError as PlaywrightTimeoutError,
    async_playwright,
)

# ─── Paths & config ────────────────────────────────────────────────────────

ROOT = Path(__file__).resolve().parents[2]
load_dotenv(ROOT / ".env")

OUTPUT_DIR = ROOT / "data" / "raw"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
OUTPUT_FILE = OUTPUT_DIR / "emploitic_jobs.json"
CHECKPOINT_FILE = OUTPUT_DIR / "emploitic_seen.json"
USER_DATA_DIR = ROOT / "data" / "raw" / ".emploitic_state"
USER_DATA_DIR.mkdir(parents=True, exist_ok=True)

HEADLESS = os.getenv("EMPLOITIC_HEADLESS", "false").lower() in ("1", "true", "yes")
MAX_PAGES = int(os.getenv("EMPLOITIC_MAX_PAGES", "5"))
MAX_PER_POSITION = int(os.getenv("EMPLOITIC_MAX_PER_POSITION", "30"))
POSITIONS_LIMIT = int(os.getenv("EMPLOITIC_POSITIONS_LIMIT", "0"))

EMAIL = os.getenv("EMPLOITIC_EMAIL", "").strip()
PASSWORD = os.getenv("EMPLOITIC_PASSWORD", "").strip()

POSITIONS = [
    # Core dev / English
    "Software Engineer", "Software Developer", "Web Developer",
    "Full Stack Developer", "Frontend Developer", "Backend Developer",
    "Mobile Developer", "Flutter Developer", "React Developer",
    # Data / AI
    "Data Analyst", "Data Scientist", "Data Engineer",
    "Machine Learning Engineer", "AI Engineer",
    # Infrastructure / Security
    "DevOps Engineer", "Cloud Engineer", "System Administrator",
    "Cybersecurity Engineer", "Security Analyst",
    # French
    "Développeur", "Développeur Web", "Développeur Full Stack",
    "Développeur Mobile", "Ingénieur Informatique", "Ingénieur Logiciel",
    "Ingénieur Systèmes", "Ingénieur Réseau", "Ingénieur Data", "Ingénieur IA",
    "Administrateur Système", "Administrateur Réseau", "DevOps", "Cloud",
    "Informaticien", "Technicien Supérieur Informatique",
    "Support Informatique", "Maintenance Informatique",
    # Arabic
    "اعلام الي", "مهندس اعلام الي", "مطور ويب", "مطور تطبيقات",
]

# Skill ontology used to extract technologies from the description text.
SKILL_VOCAB = {
    # Languages
    "Python", "Java", "JavaScript", "TypeScript", "C#", "C++",
    "PHP", "Ruby", "Go", "Rust", "Kotlin", "Swift", "Scala",
    # Web / frameworks
    "React", "Angular", "Vue", "Next.js", "Nuxt", "Svelte",
    "Node.js", "Express", "Django", "Flask", "FastAPI",
    "Spring Boot", "Spring", ".NET", "ASP.NET", "Laravel", "Symfony", "CodeIgniter",
    # Mobile
    "Flutter", "React Native", "Ionic", "Xamarin",
    # Data / ML
    "Pandas", "NumPy", "SciPy", "Scikit-learn", "TensorFlow", "PyTorch",
    "Keras", "Hugging Face", "Transformers", "LangChain",
    # Databases
    "SQL", "PostgreSQL", "MySQL", "Oracle", "SQL Server", "MongoDB",
    "Redis", "Cassandra", "Elasticsearch", "Firebase",
    # Cloud / DevOps
    "Docker", "Kubernetes", "Terraform", "Ansible", "Jenkins", "GitLab CI",
    "GitHub Actions", "CI/CD", "AWS", "Azure", "GCP", "Google Cloud",
    # Tools
    "Git", "Jira", "Confluence", "Linux", "Windows Server", "Bash", "PowerShell",
    # BI / Data
    "Power BI", "Tableau", "Talend", "Excel", "VBA", "Looker", "Qlik",
    # Networking / Security
    "Cisco", "Mikrotik", "VPN", "Firewall", "WAF", "SIEM", "OWASP",
    # Office
    "AutoCAD", "SAP", "Odoo",
}


# ─── Logging ───────────────────────────────────────────────────────────────

_INTERRUPTED = False


def log(msg: str, level: str = "INFO") -> None:
    ts = datetime.now().strftime("%H:%M:%S")
    icon = {"INFO": "->", "WARN": "!", "ERR": "X", "OK": "OK"}.get(level, "*")
    try:
        print(f"[{ts}] {icon} {msg}", flush=True)
    except UnicodeEncodeError:
        print(f"[{ts}] {icon} {msg.encode('ascii', 'replace').decode()}", flush=True)


# ─── Helpers ───────────────────────────────────────────────────────────────

async def short_pause() -> None:
    await asyncio.sleep(random.uniform(1.5, 3.0))

async def long_pause() -> None:
    delay = random.uniform(4.0, 8.0)
    await asyncio.sleep(delay)

async def micro_pause() -> None:
    await asyncio.sleep(random.uniform(0.3, 0.8))

async def human_scroll(page: Page, steps: int = 6) -> None:
    for _ in range(steps):
        try:
            await page.mouse.wheel(0, random.randint(200, 500))
            await micro_pause()
        except Exception:
            return


def strip_html(html: str) -> str:
    """Return readable plain text from an HTML fragment."""
    if not html:
        return ""
    # Replace common block tags with newlines before stripping
    text = re.sub(r"</(p|div|li|h[1-6]|br)>", "\n", html, flags=re.I)
    text = re.sub(r"<br\s*/?>", "\n", text, flags=re.I)
    text = re.sub(r"<[^>]+>", "", text)
    text = unescape(text)
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n\s*\n+", "\n\n", text).strip()
    return text


def extract_skills(text: str) -> list[str]:
    """Find skills from SKILL_VOCAB in the text (case-insensitive, word-boundary)."""
    if not text:
        return []
    found: list[str] = []
    seen: set[str] = set()
    lower_text = text.lower()
    for skill in SKILL_VOCAB:
        s = skill.strip().lower()
        if not s or s in seen:
            continue
        # Word-boundary match so "react" doesn't match "reactive"
        if re.search(rf"\b{re.escape(s)}\b", lower_text):
            seen.add(s)
            found.append(skill.strip())
    return found


def job_id_from_url(url: str) -> str:
    return "emp_" + hashlib.sha256(url.encode("utf-8")).hexdigest()[:12]


def classify_work_mode(text: str | None) -> str:
    if not text:
        return "onsite"
    t = text.lower()
    if "hybrid" in t:
        return "hybrid"
    if "télétravail" in t or "teletravail" in t or "remote" in t or "à distance" in t:
        return "remote"
    return "onsite"


def load_checkpoint() -> set[str]:
    if CHECKPOINT_FILE.exists():
        try:
            return set(json.loads(CHECKPOINT_FILE.read_text(encoding="utf-8")))
        except (json.JSONDecodeError, OSError):
            return set()
    return set()


def save_checkpoint(seen: set[str]) -> None:
    try:
        CHECKPOINT_FILE.write_text(
            json.dumps(sorted(seen), indent=2), encoding="utf-8"
        )
    except OSError as e:
        log(f"failed to save checkpoint: {e}", "WARN")


def load_existing() -> list[dict]:
    if OUTPUT_FILE.exists():
        try:
            return json.loads(OUTPUT_FILE.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            return []
    return []


def save_jobs(jobs: list[dict]) -> None:
    try:
        OUTPUT_FILE.write_text(
            json.dumps(jobs, ensure_ascii=False, indent=2), encoding="utf-8"
        )
    except OSError as e:
        log(f"failed to save jobs: {e}", "ERR")


# ─── Login ─────────────────────────────────────────────────────────────────

async def is_logged_in(page: Page) -> bool:
    try:
        await page.wait_for_selector("a:has-text('Se connecter')", timeout=2_000)
        return False
    except PlaywrightTimeoutError:
        return True


async def login(page: Page, email: str, password: str) -> bool:
    if not email or not password:
        log("EMPLOITIC_EMAIL / EMPLOITIC_PASSWORD missing in .env", "ERR")
        return False
    try:
        log("opening homepage")
        await page.goto("https://emploitic.com/", timeout=30_000, wait_until="domcontentloaded")
        await short_pause()
        if await is_logged_in(page):
            log("already logged in (session restored)", "OK")
            return True

        log("clicking 'Se connecter'")
        await page.locator("a:has-text('Se connecter')").first.click()
        await page.wait_for_selector("input#username", timeout=10_000)
        await page.fill("input#username", email)
        await short_pause()
        await page.fill("input#password", password)
        await page.press("input#password", "Enter")
        await page.wait_for_load_state("networkidle", timeout=15_000)

        if await is_logged_in(page):
            log("login successful", "OK")
            return True
        log("login submitted but session didn't establish (2FA or captcha?)", "ERR")
        return False
    except (PlaywrightTimeoutError, Exception) as e:
        log(f"login failed: {e}", "ERR")
        return False


# ─── Search results: collect job URLs ──────────────────────────────────────

async def get_total_pages(page: Page) -> int:
    """Read the pagination block to count total pages. Returns 1 if absent."""
    try:
        items = page.locator(
            '[data-testid="pagination"] li a.MuiPaginationItem-page'
        )
        count = await items.count()
        max_page = 1
        for i in range(count):
            try:
                label = await items.nth(i).get_attribute("aria-label")
                if label and label.startswith("page "):
                    n = int(label.split()[-1])
                    if n > max_page:
                        max_page = n
            except Exception:
                continue
        return max_page
    except Exception:
        return 1


async def _harvest_cards_on_current_page(page: Page, urls: list[str]) -> int:
    """Collect job-card hrefs from whatever list is currently visible.
    Returns the number of NEW urls (not already in `urls`). Modifies `urls` in place."""
    try:
        await page.wait_for_selector(
            'li[data-testid="jobs-item"]', timeout=6_000
        )
    except PlaywrightTimeoutError:
        return 0

    await human_scroll(page, steps=3)
    items = page.locator('li[data-testid="jobs-item"]')
    count = await items.count()
    new_count = 0
    for i in range(count):
        try:
            href = await items.nth(i).locator("a").first.get_attribute("href")
            if href and href not in urls:
                urls.append(href)
                new_count += 1
        except Exception:
            continue
    return new_count


async def _walk_current_tab_pagination(
    page: Page, position: str, urls: list[str], tab_label: str
) -> None:
    """Walk every paginated result for whichever tab is currently active.
    Appends new URLs to `urls`. Stops at MAX_PAGES / MAX_PER_POSITION."""
    base = "https://emploitic.com/offres-d-emploi"
    for page_num in range(1, (MAX_PAGES or 999) + 1):
        if _INTERRUPTED:
            break
        nav_url = f"{base}?{urlencode({'search': position, 'page': page_num}, quote_via=quote)}"
        try:
            await page.goto(nav_url, timeout=20_000, wait_until="domcontentloaded")
            await short_pause()
        except Exception as e:
            log(f"  X [{tab_label}] failed to load page {page_num}: {e}", "WARN")
            break

        # If this is the "Pour toi" pass, re-activate that tab after each nav,
        # because navigating defaults back to "Toutes".
        if tab_label == "Pour toi":
            if not await activate_pour_toi_tab(page):
                log(f"  ! [{tab_label}] could not re-activate tab on page {page_num}", "WARN")
                break

        new_count = await _harvest_cards_on_current_page(page, urls)
        log(f"  [{tab_label}] page {page_num}: {new_count} new urls (total so far: {len(urls)})")

        if MAX_PER_POSITION and len(urls) >= MAX_PER_POSITION:
            log(f"  reached MAX_PER_POSITION cap ({MAX_PER_POSITION})", "INFO")
            del urls[MAX_PER_POSITION:]
            return

        # Stop if we're past the last page
        if page_num == 1:
            total = await get_total_pages(page)
            if total <= 1:
                break
            if MAX_PAGES and total > MAX_PAGES:
                total = MAX_PAGES
        else:
            # Bail out when we hit a page with zero new urls
            if new_count == 0:
                break
        await long_pause()


async def activate_pour_toi_tab(page: Page) -> bool:
    """Click the 'Pour toi' (recommended) tab and wait for it to become active.
    Returns True if the tab is selected afterwards, False otherwise."""
    try:
        tab = page.locator('button[data-testid="recommended-jobs-tab"]').first
        # Visible & clickable check
        if not await tab.is_visible(timeout=3000):
            return False
        # If already selected, nothing to do
        already = await tab.get_attribute("aria-selected")
        if already != "true":
            await tab.click()
            # Wait until aria-selected flips to true (or short delay)
            try:
                await page.wait_for_function(
                    """() => {
                        const t = document.querySelector('button[data-testid="recommended-jobs-tab"]');
                        return t && t.getAttribute('aria-selected') === 'true';
                    }""",
                    timeout=5000,
                )
            except PlaywrightTimeoutError:
                pass
        # Give the new list time to render
        await page.wait_for_load_state("networkidle", timeout=8_000)
        await short_pause()
        # Confirm selection
        selected = await tab.get_attribute("aria-selected")
        return selected == "true"
    except Exception as e:
        log(f"  X activate_pour_toi_tab failed: {e}", "WARN")
        return False


async def collect_urls_for_position(page: Page, position: str) -> list[str]:
    """Walk every paginated result for `position` across BOTH tabs:
       1. 'Toutes' (default)
       2. 'Pour toi' (recommended) — only if the tab is exposed for this account
    Returns the union of detail URLs found in both tabs."""
    urls: list[str] = []

    # Pass 1: default "Toutes" tab
    await _walk_current_tab_pagination(page, position, urls, tab_label="Toutes")
    toutes_count = len(urls)

    if _INTERRUPTED:
        return urls
    if MAX_PER_POSITION and len(urls) >= MAX_PER_POSITION:
        return urls

    # Pass 2: switch to "Pour toi" and walk it
    log(f"  switching to 'Pour toi' tab…")
    # Navigate to page 1 so the tab control is in view, then click it
    first_page_url = f"https://emploitic.com/offres-d-emploi?{urlencode({'search': position, 'page': 1}, quote_via=quote)}"
    try:
        await page.goto(first_page_url, timeout=20_000, wait_until="domcontentloaded")
        await short_pause()
    except Exception as e:
        log(f"  X could not return to page 1 for Pour toi: {e}", "WARN")
        return urls

    if not await activate_pour_toi_tab(page):
        log("  ! 'Pour toi' tab not available — skipping recommendations pass", "WARN")
        return urls

    await _walk_current_tab_pagination(page, position, urls, tab_label="Pour toi")
    pour_toi_count = len(urls) - toutes_count
    log(f"  collected {toutes_count} from Toutes + {pour_toi_count} additional from Pour toi", "OK")
    return urls


# ─── Job detail scrape ─────────────────────────────────────────────────────

async def safe_text(page: Page, selector: str, timeout: int = 2500) -> str | None:
    try:
        return (await page.locator(selector).first.inner_text(timeout=timeout)).strip()
    except Exception:
        return None


async def safe_attr(page: Page, selector: str, attr: str, timeout: int = 2500) -> str | None:
    try:
        return await page.locator(selector).first.get_attribute(attr, timeout=timeout)
    except Exception:
        return None


async def extract_json_ld(page: Page) -> dict | None:
    """Return the first JobPosting JSON-LD blob on the page, or None."""
    try:
        scripts = page.locator('script[type="application/ld+json"]')
        count = await scripts.count()
        for i in range(count):
            try:
                raw = await scripts.nth(i).text_content()
                if not raw:
                    continue
                data = json.loads(raw)
                # Some sites embed an array; flatten
                candidates = data if isinstance(data, list) else [data]
                for c in candidates:
                    if isinstance(c, dict) and c.get("@type") == "JobPosting":
                        return c
            except (json.JSONDecodeError, Exception):
                continue
        return None
    except Exception:
        return None


async def extract_pair_value(page: Page, label: str) -> str | None:
    """Extract the second <p> from a [data-testid="pair-item"] block matching label."""
    try:
        loc = page.locator(
            f'div[data-testid="pair-item"]:has-text("{label}") p'
        )
        n = await loc.count()
        if n >= 2:
            return (await loc.nth(1).inner_text()).strip()
        if n == 1:
            return (await loc.nth(0).inner_text()).strip()
    except Exception:
        return None
    return None


async def scrape_job(context: BrowserContext, url: str, keyword: str = "") -> dict | None:
    if not url.startswith("http"):
        url = "https://emploitic.com" + url
    page = await context.new_page()
    try:
        try:
            await page.goto(url, timeout=25_000, wait_until="domcontentloaded")
        except PlaywrightTimeoutError:
            log(f"  X goto timeout: {url}", "WARN")
            return None

        # Anchor on the title element so we know hydration finished
        try:
            await page.wait_for_selector("h1", timeout=10_000)
        except PlaywrightTimeoutError:
            log(f"  X no <h1>: {url}", "WARN")
            return None

        # Primary source: JSON-LD
        jsonld = await extract_json_ld(page)

        # Title
        title = (jsonld or {}).get("title") or await safe_text(page, "h1")

        # Organisation
        org = (jsonld or {}).get("hiringOrganization") or {}
        company = (
            org.get("name")
            if isinstance(org, dict) else None
        ) or await safe_text(page, "h2")
        logo_url = org.get("logo") if isinstance(org, dict) else None

        # Description (HTML)
        description_html = (jsonld or {}).get("description")
        if not description_html:
            # Fallback to .mui-1dpesrd inside paper-announce-details
            try:
                el = page.locator(
                    "[data-testid='paper-announce-details'] .mui-1dpesrd"
                ).first
                description_html = await el.inner_html(timeout=3000)
            except Exception:
                description_html = None
        if not description_html:
            try:
                el = page.locator(".mui-1dpesrd").first
                description_html = await el.inner_html(timeout=3000)
            except Exception:
                description_html = None
        description = strip_html(description_html or "")

        # Location / wilaya
        wilaya = None
        city = None
        loc_list = (jsonld or {}).get("jobLocation") or []
        if isinstance(loc_list, dict):
            loc_list = [loc_list]
        if isinstance(loc_list, list) and loc_list:
            addr = loc_list[0].get("address") or {}
            locality = addr.get("addressLocality") if isinstance(addr, dict) else None
            if isinstance(locality, str):
                # Format is typically "Ouled Moussa, Daïra X, Boumerdès, Algérie"
                parts = [p.strip() for p in locality.split(",") if p.strip()]
                if parts:
                    # Last non-Algeria part is usually the wilaya
                    cleaned = [p for p in parts if p.lower() != "algérie"]
                    if cleaned:
                        wilaya = cleaned[-1]
                        if len(cleaned) > 1:
                            city = cleaned[0]
        if not wilaya:
            raw_loc = await extract_pair_value(page, "Lieu de travail")
            if raw_loc:
                wilaya = raw_loc.split(",")[0].strip()

        # Work mode — look at the location text for hybrid/remote markers
        # Emploitic seldom exposes work mode as a separate field. Best signal is
        # the location text + the description's first 500 chars.
        mode_hint = " ".join(filter(None, [
            (loc_list[0].get("address") or {}).get("addressLocality") if loc_list and isinstance(loc_list, list) else "",
            description[:500] if description else "",
        ]))
        work_mode = classify_work_mode(mode_hint)

        # Other structured pairs
        sector = await extract_pair_value(page, "Secteur d'activité")
        end_date_raw = await extract_pair_value(page, "Date d'expiration")
        experience = (
            (jsonld or {}).get("experienceRequirements")
            or await extract_pair_value(page, "Niveau de poste")
            or "unknown"
        )
        contract = await extract_pair_value(page, "Type de contrat") or "unknown"

        education = "unknown"
        edu_req = (jsonld or {}).get("educationRequirements")
        if isinstance(edu_req, dict):
            education = edu_req.get("credentialCategory") or "unknown"
        elif isinstance(edu_req, str):
            education = edu_req
        if education == "unknown":
            education = await extract_pair_value(page, "Niveau d'étude") or "unknown"

        posted_date_iso = (jsonld or {}).get("datePosted")
        end_date_iso = (jsonld or {}).get("validThrough")

        def iso_to_date(s: Any) -> str | None:
            if not isinstance(s, str):
                return None
            try:
                return datetime.fromisoformat(s.replace("Z", "+00:00")).strftime("%Y-%m-%d")
            except ValueError:
                # Try plain "YYYY-MM-DD..."
                m = re.match(r"^(\d{4}-\d{2}-\d{2})", s)
                return m.group(1) if m else None

        posted_date = iso_to_date(posted_date_iso) or datetime.now().strftime("%Y-%m-%d")
        end_date = iso_to_date(end_date_iso)

        if not title:
            log(f"  X title missing, skipping: {url}", "WARN")
            return None

        skills = extract_skills(description)

        return {
            "job_id": job_id_from_url(url),
            "job_title": title,
            "company": company or "Entreprise anonyme",
            "wilaya": wilaya or "N/A",
            "city": city,
            "work_mode": work_mode,
            "contract_type": contract or "unknown",
            "experience_level": experience or "unknown",
            "education_level": education or "unknown",
            "sector": sector,
            "skills": skills,
            "description": description,
            "description_html": description_html or "",
            "logo_url": logo_url,
            "source": "emploitic",
            "url": url,
            "posted_date": posted_date,
            "end_date": end_date,
            "scraped_at": datetime.now().isoformat(timespec="seconds"),
            "keyword": keyword,
        }
    except Exception as e:
        log(f"  X scrape_job failed [{url}]: {e}", "ERR")
        return None
    finally:
        try:
            await page.close()
        except Exception:
            pass


# ─── Main runner ───────────────────────────────────────────────────────────

async def run() -> dict:
    if not EMAIL or not PASSWORD:
        log("missing credentials — set EMPLOITIC_EMAIL and EMPLOITIC_PASSWORD in .env", "ERR")
        return {"status": "skipped", "reason": "missing-credentials", "jobs": 0}

    positions = POSITIONS if POSITIONS_LIMIT <= 0 else POSITIONS[:POSITIONS_LIMIT]
    if POSITIONS_LIMIT > 0:
        log(f"EMPLOITIC_POSITIONS_LIMIT={POSITIONS_LIMIT} → {len(positions)} queries only", "INFO")
    log(f"MAX_PAGES={MAX_PAGES or 'unlimited'}  MAX_PER_POSITION={MAX_PER_POSITION or 'unlimited'}  HEADLESS={HEADLESS}")

    seen = load_checkpoint()
    jobs = load_existing()
    log(f"resuming with {len(jobs)} existing jobs, {len(seen)} URLs already scraped")

    try:
        async with async_playwright() as pw:
            try:
                context = await pw.chromium.launch_persistent_context(
                    user_data_dir=str(USER_DATA_DIR),
                    headless=HEADLESS,
                    viewport={"width": 1280, "height": 800},
                    locale="fr-FR",
                    user_agent=(
                        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                        "AppleWebKit/537.36 (KHTML, like Gecko) "
                        "Chrome/122.0.0.0 Safari/537.36"
                    ),
                )
            except Exception as e:
                msg = str(e)
                if "Executable doesn't exist" in msg or "chromium" in msg.lower():
                    log("Chromium browser is not installed. Run: playwright install chromium", "ERR")
                else:
                    log(f"failed to launch browser: {e}", "ERR")
                return {"status": "error", "reason": str(e), "jobs": len(jobs)}

            try:
                page = await context.new_page()
                if not await login(page, EMAIL, PASSWORD):
                    return {"status": "auth-failed", "jobs": len(jobs)}

                added = 0
                for idx, position in enumerate(positions, start=1):
                    if _INTERRUPTED:
                        log("interrupt flag set — stopping early and saving", "WARN")
                        break
                    log(f"[{idx}/{len(positions)}] querying: {position!r}")
                    try:
                        urls = await collect_urls_for_position(page, position)
                    except Exception as e:
                        log(f"  X collect_urls_for_position crashed: {e}", "ERR")
                        urls = []

                    new_urls = [u for u in urls if u not in seen]
                    log(f"  found {len(urls)} cards, {len(new_urls)} new for this run")

                    for u in new_urls:
                        if _INTERRUPTED:
                            break
                        full_url = u if u.startswith("http") else "https://emploitic.com" + u
                        job = await scrape_job(context, full_url, keyword=position)
                        seen.add(u)
                        if job:
                            jobs.append(job)
                            added += 1
                        await short_pause()

                    # incremental save after each position
                    save_jobs(jobs)
                    save_checkpoint(seen)
                    if idx < len(positions) and not _INTERRUPTED:
                        await long_pause()

                status = "interrupted" if _INTERRUPTED else "ok"
                log(f"done [{status}]: {added} new, {len(jobs)} total", "OK")
                return {"status": status, "jobs": len(jobs), "added": added}
            except asyncio.CancelledError:
                log("cancelled — saving partial output", "WARN")
                save_jobs(jobs)
                save_checkpoint(seen)
                return {"status": "cancelled", "jobs": len(jobs)}
            except Exception:
                log("unexpected error:\n" + traceback.format_exc(), "ERR")
                save_jobs(jobs)
                save_checkpoint(seen)
                return {"status": "error", "jobs": len(jobs)}
            finally:
                try:
                    await context.close()
                except Exception:
                    pass
    except asyncio.CancelledError:
        log("playwright startup cancelled", "WARN")
        return {"status": "cancelled-startup", "jobs": len(jobs)}


async def main():
    """Async entry point used by the orchestrator."""
    try:
        return await run()
    except KeyboardInterrupt:
        return {"status": "interrupted", "jobs": 0}


# ─── Direct execution ──────────────────────────────────────────────────────

if __name__ == "__main__":
    def _on_sigint(*_):
        global _INTERRUPTED
        if _INTERRUPTED:
            log("second Ctrl+C — forcing exit", "WARN")
            os._exit(130)
        _INTERRUPTED = True
        log("interrupt requested — will save and exit after current step", "WARN")

    import signal
    try:
        signal.signal(signal.SIGINT, _on_sigint)
        if hasattr(signal, "SIGBREAK"):
            signal.signal(signal.SIGBREAK, _on_sigint)
    except Exception:
        pass

    try:
        result = asyncio.run(run())
        print(json.dumps(result, indent=2, ensure_ascii=False))
        sys.exit(0 if result.get("status") in ("ok", "interrupted") else 1)
    except KeyboardInterrupt:
        print("\nInterrupted.")
        sys.exit(130)
