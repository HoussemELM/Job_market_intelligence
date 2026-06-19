"""
scraping_telegram.py
─────────────────────────────────────────────────────────────
Telethon-based scraper for Algerian IT job Telegram channels.
Collects messages that mention job/hiring keywords from
well-known Algerian tech & recruitment channels.

Prerequisites:
    1. Get your Telegram API credentials at https://my.telegram.org/apps
    2. Add to your .env:
           TELEGRAM_API_ID=your_api_id
           TELEGRAM_API_HASH=your_api_hash
           TELEGRAM_PHONE=+213xxxxxxxxx    (your account phone number)
    3. pip install telethon python-dotenv

Run:
    python scripts/scrapers/scraping_telegram.py
"""

import asyncio
import json
import os
import re
from datetime import datetime, timezone
from dotenv import load_dotenv

load_dotenv(
    dotenv_path=os.path.join(os.path.dirname(__file__), "..", "..", ".env")
)

try:
    from telethon import TelegramClient
    from telethon.tl.types import Message
    TELETHON_AVAILABLE = True
except ImportError:
    TELETHON_AVAILABLE = False
    print("⚠️  Telethon not installed. Run: pip install telethon")

# ──────────────────────────────────────────────
# CONFIGURATION
# ──────────────────────────────────────────────

API_ID    = int(os.getenv("TELEGRAM_API_ID", "0"))
API_HASH  = os.getenv("TELEGRAM_API_HASH", "")
PHONE     = os.getenv("TELEGRAM_PHONE", "")

SESSION_FILE = os.path.join(
    os.path.dirname(__file__), "..", "..", "data", "raw", "telegram_session"
)
OUTPUT_FILE = os.path.join(
    os.path.dirname(__file__), "..", "..", "data", "raw", "telegram_raw.json"
)

# ── CHANNELS ─────────────────────────────────────────────────────────────────
# Telegram channels to scrape. Each entry is the *username* (the part after @),
# WITHOUT the leading @, e.g. "EmploisAlgerieTelegram" (not "@EmploisAlgerieTelegram"
# and not "https://t.me/EmploisAlgerieTelegram").
#
# How to find more channels:
#   1. In the Telegram app, tap the search bar and type "emploi algerie",
#      "jobs DZ", "recrutement", "IT algerie" etc. Public channels show up
#      with @username — that's what goes in this list.
#   2. Browse https://tgstat.com/ (Telegram channel directory) — filter by
#      Algeria + Career/Jobs.
#   3. Ask in your network — most Algerian IT job channels spread by
#      word-of-mouth on LinkedIn or in group chats.
#
# How to verify a handle BEFORE adding it here:
#   - Visit https://t.me/<username> in a browser. If you see a real channel
#     page, the handle works. If you see "If you have Telegram, you can..."
#     but no preview content, the channel may be private or have hidden its
#     preview.
#
# The script logs "Could not access @<name>: No user has..." for handles
# that don't resolve — that's harmless, it just skips them.
CHANNELS = [
    # Verified public channels (from t.me/s/<name> web previews)
    "EmploisAlgerieTelegram",   # Emplois Algérie — general jobs across sectors
    "recrutement_dz",           # Resolved during a prior run (0 matches that time)
    # Add more channels below as you find them.
    # "your_channel_handle_here",
]

# Keywords that indicate a job posting (FR/AR/EN)
JOB_KEYWORDS = [
    # French
    "recrute", "recrutement", "offre d'emploi", "poste", "cherche",
    "développeur", "ingénieur", "informaticien", "technicien",
    "CDI", "CDD", "stage", "freelance", "télétravail",
    "candidature", "cv", "postuler", "embauche",
    # Arabic
    "توظيف", "مطلوب", "يبحث", "وظيفة", "فرصة عمل", "مبرمج",
    "مهندس", "مطور", "تقني", "شركة", "تدريب",
    # English
    "hiring", "job", "developer", "engineer", "remote", "apply",
    "position", "vacancy", "internship",
]

# Date range filter — only keep 2025 and 2026 posts
MIN_YEAR = 2025
MAX_YEAR = 2026

# Max messages to fetch per channel
MESSAGES_LIMIT = 3000

# ──────────────────────────────────────────────
# HELPERS
# ──────────────────────────────────────────────

def is_job_post(text: str) -> bool:
    """Return True if the message text looks like a job posting."""
    if not text or len(text) < 30:
        return False
    lower = text.lower()
    return any(kw.lower() in lower for kw in JOB_KEYWORDS)


def extract_wilaya(text: str) -> str | None:
    """Detect a wilaya name in the message."""
    WILAYAS = [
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
    lower = text.lower()
    for w in WILAYAS:
        if w.lower() in lower:
            return w
    return None


def extract_title(text: str) -> str | None:
    """
    Try to extract a job title from a Telegram message.
    Common patterns: "Recrute: Developer Python", "Poste: Data Analyst"
    """
    patterns = [
        r"(?:poste|position|titre|role|recrute\s*(?:un|une|:))[\s:]+([^\n]{5,60})",
        r"(?:offre d'emploi|job offer|hiring)[\s:]+([^\n]{5,60})",
        r"(?:مطلوب|وظيفة|فرصة عمل)[\s:]+([^\n]{5,60})",
    ]
    for pat in patterns:
        m = re.search(pat, text, re.IGNORECASE)
        if m:
            return m.group(1).strip()

    # Fallback: first non-empty line
    lines = [l.strip() for l in text.split("\n") if l.strip()]
    if lines:
        first = lines[0]
        if 5 <= len(first) <= 100:
            return first
    return None


def extract_contract(text: str) -> str | None:
    """Detect contract type from message text."""
    upper = text.upper()
    if re.search(r"\bCDI\b", upper): return "CDI"
    if re.search(r"\bCDD\b", upper): return "CDD"
    if re.search(r"\bFREELANCE\b", upper): return "Freelance"
    if re.search(r"\bSTAGE\b|\bSTAGIAIRE\b|\bINTERNSHIP\b", upper): return "Stage"
    return None


def extract_work_mode(text: str) -> str | None:
    """Detect remote / hybrid / onsite."""
    upper = text.upper()
    if re.search(r"TÉLÉTRAVAIL|TELETRAVAIL|REMOTE|À DISTANCE", upper): return "remote"
    if re.search(r"HYBRIDE|HYBRID", upper): return "hybrid"
    return "onsite"


def parse_message(msg: "Message", channel: str) -> dict | None:
    """Parse a Telegram message into a structured job record."""
    text = msg.text or msg.message or ""
    if not is_job_post(text):
        return None

    date_obj = msg.date
    if isinstance(date_obj, datetime):
        year = date_obj.year
        posted_date = date_obj.strftime("%Y-%m-%d")
    else:
        return None

    # Date filter
    if year < MIN_YEAR or year > MAX_YEAR:
        return None

    return {
        "job_title":     extract_title(text),
        "company":       None,
        "wilaya":        extract_wilaya(text),
        "work_mode":     extract_work_mode(text),
        "contract_type": extract_contract(text),
        "description":   text[:3000],
        "source":        f"telegram:{channel}",
        "url":           f"https://t.me/{channel}/{msg.id}",
        "posted_date":   posted_date,
        "scraped_date":  datetime.now().strftime("%Y-%m-%d"),
    }

# ──────────────────────────────────────────────
# MAIN SCRAPER
# ──────────────────────────────────────────────

async def scrape_telegram():
    if not TELETHON_AVAILABLE:
        print("❌ Telethon not installed. Exiting.")
        return

    if not API_ID or not API_HASH or not PHONE:
        print(
            "❌ Missing Telegram credentials in .env.\n"
            "   Set TELEGRAM_API_ID, TELEGRAM_API_HASH, TELEGRAM_PHONE."
        )
        return

    os.makedirs(os.path.dirname(OUTPUT_FILE), exist_ok=True)
    all_jobs: list[dict] = []

    async with TelegramClient(SESSION_FILE, API_ID, API_HASH) as client:
        await client.start(phone=PHONE)
        print("✅ Telegram client started.")

        for channel in CHANNELS:
            print(f"\n{'='*60}")
            print(f"📡 Channel: @{channel}")
            try:
                entity = await client.get_entity(channel)
                count = 0
                async for msg in client.iter_messages(entity, limit=MESSAGES_LIMIT):
                    record = parse_message(msg, channel)
                    if record:
                        all_jobs.append(record)
                        count += 1

                print(f"  ✅ {count} job posts collected")

            except Exception as e:
                print(f"  ⚠️  Could not access @{channel}: {e}")

    # Save
    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(all_jobs, f, indent=2, ensure_ascii=False)

    print(f"\n{'='*60}")
    print(f"💾 Saved {len(all_jobs)} Telegram job posts → {OUTPUT_FILE}")


if __name__ == "__main__":
    asyncio.run(scrape_telegram())
