"""
merge_clean.py
─────────────────────────────────────────────────────────────────────────────
Merge + clean the three primary raw scrape files into ONE unified dataset.

Inputs  (data/raw/)
  - cs_jobs_algeria_raw.csv     (ouedkniss + telegram, share a schema)
  - linkedin_raw.csv
  - emploitic_jobs.json         (CURRENT scraper output — rich schema with
                                 job_id, skills[], description, sector,
                                 education_level, city, logo_url, …)
  - emploitic_raw.json          (LEGACY scraper output — kept as fallback;
                                 may contain trailing NULL-byte padding.
                                 Records from this file are auto-detected
                                 by the loader and migrated in-place.)

Outputs (data/processed/ and data/final/)
  - data/processed/cs_jobs_clean.csv
  - data/processed/linkedin_clean.csv
  - data/processed/emploitic_clean.csv
  - data/final/algeria_it_jobs_merged.csv
  - data/final/algeria_it_jobs_merged.json

Unified schema produced
  job_id, job_title, company, wilaya, city, work_mode, contract_type,
  experience_level, experience_years, posted_date, end_date,
  source, url, raw_description, keyword, language, scraped_date

Why this lives in its own module
  Both `app.py` and `notebooks/data_merging_and_cleaning.ipynb` import the
  functions here. One source of truth — change the cleaning logic in one
  place and both the pipeline AND the notebook pick it up automatically.

CLI usage
  python scripts/processing/merge_clean.py
"""

from __future__ import annotations

import csv
import hashlib
import json
import re
import sys
import unicodedata
from datetime import datetime
from pathlib import Path
from typing import Optional

import pandas as pd

# ─────────────────────────────────────────────────────────────────────────────
# PATHS
# ─────────────────────────────────────────────────────────────────────────────

BASE_DIR = Path(__file__).resolve().parents[2]
RAW_DIR        = BASE_DIR / "data" / "raw"
PROCESSED_DIR  = BASE_DIR / "data" / "processed"
FINAL_DIR      = BASE_DIR / "data" / "final"

CS_FILE             = RAW_DIR / "cs_jobs_algeria_raw.csv"
CS_JSON_FALLBACK    = RAW_DIR / "ouedkniss_telegram_raw.json"   # same data as CSV, JSON form
LINKEDIN_FILE       = RAW_DIR / "linkedin_raw.csv"
LINKEDIN_EXTRA      = BASE_DIR / "data" / "linkedin_jobs.csv"   # historical export
# Three emploitic files may exist side by side. load_emploitic() reads
# ALL of them and dedups by URL — we want as many records as possible.
#   - emploitic_jobs.json:  current scraper output (rich schema)
#   - emploitic_raw.json:   legacy scraper output (kept for back-compat)
#   - emploitic_data.json:  historical export (legacy schema, ~205 records)
EMPLOITIC_JOBS_FILE = RAW_DIR / "emploitic_jobs.json"
EMPLOITIC_FILE      = RAW_DIR / "emploitic_raw.json"
EMPLOITIC_DATA_FILE = BASE_DIR / "data" / "emploitic_data.json"

# Output files of the new "v2" scrapers (ouedkniss/telegram/rekrute/trustme).
# They share a simple unified schema (job_title, company, wilaya, description,
# posted_date, url, source, [contract_type, work_mode, scraped_date]).
# Most will be empty arrays "[]" until the scrapers have actually run.
OUEDKNISS_V2_FILE   = RAW_DIR / "ouedkniss_raw.json"
TELEGRAM_V2_FILE    = RAW_DIR / "telegram_raw.json"
REKRUTE_FILE        = RAW_DIR / "rekrute_raw.json"
TRUSTME_FILE        = RAW_DIR / "trustme_raw.json"
NEW_SCRAPER_FILES   = {
    "ouedkniss": OUEDKNISS_V2_FILE,
    "telegram":  TELEGRAM_V2_FILE,
    "rekrute":   REKRUTE_FILE,
    "trustme":   TRUSTME_FILE,
}


# ─────────────────────────────────────────────────────────────────────────────
# WILAYA NORMALIZATION
# ─────────────────────────────────────────────────────────────────────────────

WILAYAS_58 = [
    "Adrar","Chlef","Laghouat","Oum El Bouaghi","Batna","Bejaia","Biskra","Bechar",
    "Blida","Bouira","Tamanrasset","Tebessa","Tlemcen","Tiaret","Tizi Ouzou","Alger",
    "Djelfa","Jijel","Setif","Saida","Skikda","Sidi Bel Abbes","Annaba","Guelma",
    "Constantine","Medea","Mostaganem","M'Sila","Mascara","Ouargla","Oran","El Bayadh",
    "Illizi","Bordj Bou Arreridj","Boumerdes","El Tarf","Tindouf","Tissemsilt","El Oued",
    "Khenchela","Souk Ahras","Tipaza","Mila","Ain Defla","Naama","Ain Temouchent",
    "Ghardaia","Relizane","Timimoun","Bordj Badji Mokhtar","Ouled Djellal","Beni Abbes",
    "In Salah","In Guezzam","Touggourt","Djanet","El M'Ghair","El Meniaa",
]

# Alias dictionary — handles French accent variants, Algiers communes, and
# common misspellings. Keys are lowercased + accent-stripped.
WILAYA_ALIASES_RAW = {
    "alger":"Alger","algiers":"Alger","alger centre":"Alger","alger-centre":"Alger",
    "kouba":"Alger","bab el oued":"Alger","ben aknoun":"Alger","hydra":"Alger",
    "el harrach":"Alger","hussein dey":"Alger","bir mourad rais":"Alger",
    "birkhadem":"Alger","el biar":"Alger","cheraga":"Alger","draria":"Alger",
    "bouzareah":"Alger","dar el beida":"Alger","rouiba":"Alger","reghaia":"Alger",
    "bab ezzouar":"Alger","saoula":"Alger","ouled fayet":"Alger",
    "setif":"Setif","sétif":"Setif",
    "bejaia":"Bejaia","béjaïa":"Bejaia","béjaia":"Bejaia",
    "boumerdes":"Boumerdes","boumerdès":"Boumerdes",
    "tizi ouzou":"Tizi Ouzou","tizi-ouzou":"Tizi Ouzou",
    "sidi bel abbes":"Sidi Bel Abbes","sba":"Sidi Bel Abbes",
    "bordj bou arreridj":"Bordj Bou Arreridj","bba":"Bordj Bou Arreridj",
    "msila":"M'Sila","m sila":"M'Sila","m'sila":"M'Sila",
    "bordj badji mokhtar":"Bordj Badji Mokhtar","bbm":"Bordj Badji Mokhtar",
    "in salah":"In Salah","ain salah":"In Salah",
    "in guezzam":"In Guezzam","ain guezzam":"In Guezzam",
    "el meghaier":"El M'Ghair","el m ghair":"El M'Ghair","el m'ghair":"El M'Ghair",
    "el meniaa":"El Meniaa","el menia":"El Meniaa",
    "remote":"Remote","télétravail":"Remote","teletravail":"Remote",
    "à distance":"Remote","a distance":"Remote","en ligne":"Remote",
}
for w in WILAYAS_58:
    WILAYA_ALIASES_RAW.setdefault(w.lower(), w)


def _strip_accents(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn")


WILAYA_ALIASES = {_strip_accents(k.lower()): v for k, v in WILAYA_ALIASES_RAW.items()}


def normalize_wilaya(value) -> Optional[str]:
    """Map any free-form location string to a canonical wilaya name (or None)."""
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return None
    s = _strip_accents(str(value).lower().strip())
    if s in ("", "nan", "n/a", "none", "unknown"):
        return None
    # Direct hit on the cleaned key
    if s in WILAYA_ALIASES:
        return WILAYA_ALIASES[s]
    # Find any alias as a substring (sorted by length so "alger centre" wins over "alger")
    for alias in sorted(WILAYA_ALIASES.keys(), key=len, reverse=True):
        if re.search(r"\b" + re.escape(alias) + r"\b", s):
            return WILAYA_ALIASES[alias]
    return None


# ─────────────────────────────────────────────────────────────────────────────
# DATE PARSING
# ─────────────────────────────────────────────────────────────────────────────

FRENCH_MONTHS = {
    "janvier":1,"février":2,"fevrier":2,"mars":3,"avril":4,"mai":5,"juin":6,
    "juillet":7,"août":8,"aout":8,"septembre":9,"octobre":10,"novembre":11,"décembre":12,"decembre":12,
}

def parse_french_date(s: str, year_hint: Optional[int] = None) -> Optional[str]:
    """Parse a French short date like '19 avril' into YYYY-MM-DD.

    If year is not present in the string, use `year_hint` (typically the
    `scraped_date` year) so we don't end up with year=1900.
    """
    if not isinstance(s, str):
        return None
    s_lower = s.lower().strip()
    m = re.search(r"(\d{1,2})\s+([a-zéûôê]+)(?:\s+(\d{4}))?", s_lower)
    if not m:
        return None
    day = int(m.group(1))
    month_name = m.group(2)
    year_in_str = m.group(3)
    month = FRENCH_MONTHS.get(month_name)
    if not month:
        return None
    year = int(year_in_str) if year_in_str else (year_hint or datetime.now().year)
    try:
        return datetime(year, month, day).strftime("%Y-%m-%d")
    except ValueError:
        return None


def parse_iso_date(s) -> Optional[str]:
    """Parse anything that looks like a date and return YYYY-MM-DD or None."""
    if s is None or (isinstance(s, float) and pd.isna(s)):
        return None
    s = str(s).strip()
    if not s or s.lower() in ("nan","none","n/a","unknown",""):
        return None
    dt = pd.to_datetime(s, errors="coerce", utc=False)
    if pd.isna(dt):
        return None
    return dt.strftime("%Y-%m-%d")


# ─────────────────────────────────────────────────────────────────────────────
# EMPLOITIC posted_date BLOB PARSING
# Real emploitic raw rows store location/date/seniority all in one field:
#   "Alger, Algérie\n19 avril\nConfirmé / Expérimenté (3 À 5 Ans)"
# Split, normalize each part, return a 4-tuple.
# ─────────────────────────────────────────────────────────────────────────────

SENIORITY_MAP = [
    (re.compile(r"sans\s*exp", re.I), "Junior", 0),
    (re.compile(r"d[ée]butant|junior", re.I), "Junior", 0),
    (re.compile(r"responsable\s+d.[ée]quipe|chef\s+de\s+projet", re.I), "Lead", None),
    (re.compile(r"confirm[ée]|exp[ée]riment[ée]", re.I), "Senior", None),
    (re.compile(r"expert|sénior|senior", re.I), "Senior", None),
]
EXP_RANGE_RE = re.compile(r"\(?\s*(\d+)\s*[àa\-]\s*(\d+)\s*ans?\s*\)?", re.I)
EXP_PLUS_RE  = re.compile(r"(\d+)\s*\+?\s*ans?", re.I)


def parse_emploitic_posted_blob(blob: str, scraped_iso: Optional[str]) -> dict:
    """
    Split emploitic's mashed 'posted_date' field into structured fields.
    Returns {city, wilaya_hint, posted_date, experience_level, experience_years}.
    """
    out = {"city": None, "wilaya_hint": None, "posted_date": None,
           "experience_level": None, "experience_years": None}
    if not isinstance(blob, str):
        return out

    lines = [ln.strip() for ln in blob.split("\n") if ln.strip()]

    # Line 1 — location like "Saoula, Daïra Bir Mourad Rais, Alger, Algérie" or "Télétravail"
    if lines:
        loc = lines[0]
        if "télétravail" in loc.lower() or "teletravail" in loc.lower():
            out["wilaya_hint"] = "Remote"
        else:
            # The wilaya is usually before the country word "Algérie".
            parts = [p.strip() for p in loc.split(",")]
            # First part is often the commune ("Saoula"); penultimate is wilaya
            if len(parts) >= 1:
                out["city"] = parts[0]
            out["wilaya_hint"] = normalize_wilaya(loc)

    # Line 2 — date
    if len(lines) >= 2:
        year_hint = int(scraped_iso[:4]) if scraped_iso else None
        out["posted_date"] = parse_french_date(lines[1], year_hint=year_hint)

    # Line 3 — seniority + years
    if len(lines) >= 3:
        s = lines[2]
        for rx, label, default_years in SENIORITY_MAP:
            if rx.search(s):
                out["experience_level"] = label
                if default_years is not None:
                    out["experience_years"] = default_years
                break
        # Years range "(3 À 5 Ans)" — pick the lower bound
        m = EXP_RANGE_RE.search(s)
        if m:
            out["experience_years"] = int(m.group(1))
        else:
            m = EXP_PLUS_RE.search(s)
            if m:
                out["experience_years"] = int(m.group(1))

    return out


# ─────────────────────────────────────────────────────────────────────────────
# LANGUAGE DETECTION (light, FR-vs-EN heuristic)
# ─────────────────────────────────────────────────────────────────────────────

FR_RE = re.compile(r"\b(le|la|les|une?|des|nous|vous|notre|votre|pour|avec|sur|développeur|expérience|maîtrise|connaissance)\b", re.I)
EN_RE = re.compile(r"\b(the|and|of|to|with|you|we|our|developer|experience|required|will|have)\b", re.I)
AR_RE = re.compile(r"[؀-ۿ]")

def detect_language(text) -> str:
    if not isinstance(text, str) or not text.strip():
        return "empty"
    if AR_RE.search(text):
        return "arabic"
    fr = len(FR_RE.findall(text))
    en = len(EN_RE.findall(text))
    if fr == 0 and en == 0:
        return "other"
    if fr > en * 1.2:
        return "french"
    if en > fr * 1.2:
        return "english"
    return "mixed"


# ─────────────────────────────────────────────────────────────────────────────
# RAW LOADERS — one per source. Each returns a list of dicts.
# ─────────────────────────────────────────────────────────────────────────────

def _load_emploitic_file(path: Path) -> list[dict]:
    """Inner helper: read one emploitic JSON file defensively."""
    if not path.exists():
        return []
    raw = path.read_text(encoding="utf-8")
    # Trim null bytes (a left-over from longer earlier scrape runs)
    cleaned = raw.replace("\x00", "").strip()
    if not cleaned:
        return []
    try:
        data = json.loads(cleaned)
    except json.JSONDecodeError:
        # Try array-concatenation case: "[...]\n[...]" => stitch them
        stitched = re.sub(r"\]\s*\[", ",", cleaned)
        try:
            data = json.loads(stitched)
        except json.JSONDecodeError:
            print(f"[emploitic] WARNING: could not parse {path.name}; treating as empty")
            return []
    if isinstance(data, dict):
        data = [data]
    return data


def load_emploitic(
    new_path: Path = EMPLOITIC_JOBS_FILE,
    legacy_path: Path = EMPLOITIC_FILE,
    extra_path: Path = EMPLOITIC_DATA_FILE,
) -> list[dict]:
    """Load emploitic records from EVERY known location:
      - emploitic_jobs.json (new scraper, rich schema)
      - emploitic_raw.json  (legacy scraper)
      - data/emploitic_data.json (historical export, ~205 legacy records)
    Records keep their original schema — normalize_emploitic auto-detects
    new vs legacy per record. Dedup is by URL to avoid double-counting jobs
    that appear in more than one file.
    """
    all_recs: list[dict] = []
    seen_urls: set[str] = set()
    for source_path in (new_path, legacy_path, extra_path):
        for r in _load_emploitic_file(source_path):
            u = (r.get("url") or "").strip()
            if u and u in seen_urls:
                continue
            if u:
                seen_urls.add(u)
            all_recs.append(r)
    return all_recs


def load_cs_jobs(
    path: Path = CS_FILE,
    json_fallback: Path = CS_JSON_FALLBACK,
) -> list[dict]:
    """Ouedkniss + Telegram share a schema. We prefer the CSV
    (cs_jobs_algeria_raw.csv) but fall back to the JSON variant
    (ouedkniss_telegram_raw.json) if the CSV is missing. Both encode the
    same fields: title, description, city, region, date, source, keyword,
    link.
    """
    if path.exists():
        with open(path, encoding="utf-8-sig", newline="") as f:
            return list(csv.DictReader(f))
    if json_fallback.exists():
        try:
            raw = json_fallback.read_text(encoding="utf-8").replace("\x00","").strip()
            data = json.loads(raw) if raw else []
            return data if isinstance(data, list) else [data]
        except json.JSONDecodeError:
            print(f"[cs_jobs] WARNING: could not parse {json_fallback.name}")
    return []


def load_linkedin(
    path: Path = LINKEDIN_FILE,
    extra_path: Path = LINKEDIN_EXTRA,
) -> list[dict]:
    """Load LinkedIn records from data/raw/linkedin_raw.csv AND the
    historical export data/linkedin_jobs.csv (if present). Dedup by URL.
    """
    all_recs: list[dict] = []
    seen_urls: set[str] = set()
    for csv_path in (path, extra_path):
        if not csv_path.exists():
            continue
        with open(csv_path, encoding="utf-8-sig", newline="") as f:
            for r in csv.DictReader(f):
                u = (r.get("url") or "").strip()
                if u and u in seen_urls:
                    continue
                if u:
                    seen_urls.add(u)
                all_recs.append(r)
    return all_recs



def load_new_scrapers(
    files: dict[str, Path] = NEW_SCRAPER_FILES,
) -> dict[str, list[dict]]:
    """Read every "v2" scraper output (ouedkniss/telegram/rekrute/trustme).
    Returns {source_name: [records]}. Missing or empty files yield []. All
    four scrapers share a simple unified schema:
        {job_title, company, wilaya, description, posted_date, url, source,
         [contract_type, work_mode, scraped_date]}
    """
    out: dict[str, list[dict]] = {}
    for source_name, path in files.items():
        recs: list[dict] = []
        if path.exists():
            try:
                raw = path.read_text(encoding="utf-8").replace("\x00","").strip()
                if raw:
                    data = json.loads(raw)
                    if isinstance(data, dict):
                        data = [data]
                    if isinstance(data, list):
                        recs = data
            except json.JSONDecodeError:
                print(f"[{source_name}] WARNING: could not parse {path.name}")
        out[source_name] = recs
    return out


def normalize_new_scraper(records: list[dict], source: str) -> pd.DataFrame:
    """Normalize a list of records emitted by one of the v2 scrapers into
    the unified SCHEMA. Designed to be schema-tolerant — any of these field
    names map to raw_description: description / content / job_description.
    """
    rows = []
    for r in records:
        rec = _empty_record()
        rec["job_title"]       = (r.get("job_title") or r.get("title") or "").strip() or None
        rec["company"]         = (r.get("company") or "").strip() or None
        rec["wilaya"]          = normalize_wilaya(r.get("wilaya") or r.get("region"))
        rec["city"]            = (r.get("city") or "").strip() or None
        rec["work_mode"]       = (r.get("work_mode") or "").lower() or "unknown"
        rec["contract_type"]   = (r.get("contract_type") or "unknown") or "unknown"
        rec["raw_description"] = (
            r.get("description") or r.get("content") or r.get("job_description") or ""
        )
        rec["posted_date"]     = parse_iso_date(r.get("posted_date") or r.get("date"))
        rec["end_date"]        = parse_iso_date(r.get("end_date"))
        rec["scraped_date"]    = parse_iso_date(r.get("scraped_date") or r.get("scraped_at"))
        rec["url"]             = (r.get("url") or r.get("link") or "").strip() or None
        rec["source"]          = source
        rec["keyword"]         = (r.get("keyword") or "").strip() or None
        rec["language"]        = detect_language(rec["raw_description"])
        rec["job_id"]          = _job_id(source[:3] or "new",
                                         rec["url"] or rec["job_title"] or "")
        rows.append(rec)
    return pd.DataFrame(rows, columns=SCHEMA)




# ─────────────────────────────────────────────────────────────────────────────
# NORMALIZERS — map each source's records into the unified schema.
# ─────────────────────────────────────────────────────────────────────────────

SCHEMA = [
    # Original 17 columns — downstream consumers (enrich.py, EDA notebooks,
    # data_cleaner.py, etc.) all rely on this exact ordering. Do NOT reorder.
    "job_id","job_title","company","wilaya","city","work_mode","contract_type",
    "experience_level","experience_years","posted_date","end_date",
    "source","url","raw_description","keyword","language","scraped_date",
    # Additive columns surfaced by the new emploitic scraper. Other sources
    # leave these as None — keeping them additive means existing code that
    # selects the 17 columns explicitly still works.
    "education_level","sector","skills","description_html","logo_url",
]


def _job_id(prefix: str, key: str) -> str:
    if not key:
        key = "missing"
    return f"{prefix}_{hashlib.md5(key.encode('utf-8')).hexdigest()[:10]}"


def _empty_record() -> dict:
    return {k: None for k in SCHEMA}


def _is_new_emploitic_record(r: dict) -> bool:
    """The new scraper writes records with `description` (full text) and
    `scraped_at` (ISO timestamp). The legacy scraper used `content` and
    `scraped_date`. Detect the variant by checking those keys."""
    return ("description" in r) or ("scraped_at" in r) or ("job_id" in r)


def _parse_experience_level_string(s) -> tuple[Optional[str], Optional[int]]:
    """Map the new emploitic `experience_level` (a short French phrase) to
    a canonical (level, years_lower_bound) tuple. Examples:
        '3 À 5 Ans'           -> ('Senior', 3)
        'Sans Expérience'     -> ('Junior', 0)
        'Débutant'            -> ('Junior', 0)
        '5 Ans Et Plus'       -> ('Senior', 5)
        'Plus De 10 Ans'      -> ('Lead',   10)
    """
    if not isinstance(s, str) or not s.strip():
        return None, None
    text = s.strip()
    years: Optional[int] = None

    # Numeric range: "3 à 5 ans" -> 3
    m = EXP_RANGE_RE.search(text)
    if m:
        years = int(m.group(1))
    else:
        m = EXP_PLUS_RE.search(text)
        if m:
            years = int(m.group(1))

    # Map to canonical level — order matters (lead before senior keyword overlap)
    label: Optional[str] = None
    for rx, lvl, default_years in SENIORITY_MAP:
        if rx.search(text):
            label = lvl
            if years is None and default_years is not None:
                years = default_years
            break

    # Fallback level from years alone
    if label is None and years is not None:
        if years <= 1:
            label = "Junior"
        elif years <= 5:
            label = "Senior"
        else:
            label = "Lead"

    return label, years


def _normalize_emploitic_new(r: dict) -> dict:
    """Map a new-schema emploitic record into the unified SCHEMA."""
    rec = _empty_record()
    rec["job_title"]       = (r.get("job_title") or "").strip() or None
    rec["company"]         = (r.get("company") or "").strip() or None
    rec["work_mode"]       = (r.get("work_mode") or "").lower() or "unknown"
    rec["contract_type"]   = (r.get("contract_type") or "unknown")
    rec["url"]             = (r.get("url") or "").strip() or None
    rec["raw_description"] = r.get("description") or ""
    rec["source"]          = "emploitic"
    rec["scraped_date"]    = parse_iso_date(r.get("scraped_at"))
    rec["end_date"]        = parse_iso_date(r.get("end_date"))
    rec["posted_date"]     = parse_iso_date(r.get("posted_date"))
    rec["city"]            = (r.get("city") or "").strip() or None
    rec["wilaya"]          = normalize_wilaya(r.get("wilaya"))
    rec["keyword"]         = (r.get("keyword") or "").strip() or None

    level, years = _parse_experience_level_string(r.get("experience_level"))
    rec["experience_level"] = level
    rec["experience_years"] = years

    # Additive columns (None on other sources)
    rec["education_level"]  = (r.get("education_level") or "").strip() or None
    rec["sector"]           = (r.get("sector") or "").strip() or None
    skills = r.get("skills")
    rec["skills"]           = skills if isinstance(skills, list) and skills else None
    rec["description_html"] = r.get("description_html") or None
    rec["logo_url"]         = r.get("logo_url") or None

    rec["language"] = detect_language(rec["raw_description"])
    # Prefer the pre-computed job_id from the scraper; otherwise hash the URL.
    rec["job_id"]   = (r.get("job_id") or "").strip() or _job_id(
        "emp", rec["url"] or rec["job_title"] or "")
    return rec


def _normalize_emploitic_legacy(r: dict) -> dict:
    """Map a legacy-schema emploitic record into the unified SCHEMA."""
    rec = _empty_record()
    rec["job_title"]       = (r.get("job_title") or "").strip() or None
    rec["company"]         = (r.get("company") or "").strip() or None
    rec["work_mode"]       = (r.get("work_mode") or "").lower() or "unknown"
    rec["contract_type"]   = (r.get("contract_type") or "unknown")
    rec["url"]             = (r.get("url") or "").strip() or None
    rec["raw_description"] = r.get("content") or ""
    rec["source"]          = "emploitic"
    rec["scraped_date"]    = parse_iso_date(r.get("scraped_date"))
    rec["end_date"]        = parse_iso_date(r.get("end_date"))

    # Legacy `posted_date` is a 3-line blob: location \n date \n seniority.
    parsed = parse_emploitic_posted_blob(r.get("posted_date"), rec["scraped_date"])
    rec["city"]              = parsed["city"]
    rec["wilaya"]            = normalize_wilaya(r.get("wilaya")) or parsed["wilaya_hint"]
    rec["posted_date"]       = parsed["posted_date"]
    rec["experience_level"]  = parsed["experience_level"]
    rec["experience_years"]  = parsed["experience_years"]

    rec["language"] = detect_language(rec["raw_description"])
    rec["job_id"]   = _job_id("emp", rec["url"] or rec["job_title"] or "")
    return rec


def normalize_emploitic(records: list[dict]) -> pd.DataFrame:
    """Normalize emploitic records (new OR legacy schema) into the unified
    DataFrame. Schema is auto-detected per record so both files can be
    concatenated upstream."""
    rows = []
    for r in records:
        if _is_new_emploitic_record(r):
            rows.append(_normalize_emploitic_new(r))
        else:
            rows.append(_normalize_emploitic_legacy(r))
    return pd.DataFrame(rows, columns=SCHEMA)


def normalize_cs_jobs(records: list[dict]) -> pd.DataFrame:
    rows = []
    for r in records:
        rec = _empty_record()
        rec["job_title"]       = (r.get("title") or "").strip() or None
        rec["raw_description"] = r.get("description") if r.get("description") not in ("nan", None) else ""
        rec["city"]            = (r.get("city") or "").strip() or None
        rec["wilaya"]          = normalize_wilaya(r.get("region")) or normalize_wilaya(r.get("city"))
        rec["posted_date"]     = parse_iso_date(r.get("date"))
        rec["source"]          = (r.get("source") or "cs_jobs").strip().lower()
        rec["keyword"]         = (r.get("keyword") or "").strip() or None
        rec["url"]             = (r.get("link") or "").strip() or None
        rec["work_mode"]       = "unknown"
        rec["contract_type"]   = "unknown"

        # Telegram rows often pack "Job title: X 🏢 Company: Y 👨🏻 Technologies: ..."
        # into the title field. Parse it to recover company.
        if rec["source"] == "telegram" and rec["job_title"]:
            t = rec["job_title"]
            m_title = re.search(r"Job title:\s*(.*?)(?:🏢|Company:|$)", t, re.I|re.S)
            m_comp  = re.search(r"Company:\s*(.*?)(?:👨|Technologies:|$)", t, re.I|re.S)
            m_tech  = re.search(r"Technologies:\s*(.*)$",                   t, re.I|re.S)
            if m_title: rec["job_title"]   = m_title.group(1).strip()
            if m_comp:  rec["company"]     = m_comp.group(1).strip()
            if m_tech and not rec["raw_description"]:
                rec["raw_description"] = f"Technologies: {m_tech.group(1).strip()}"

        rec["language"] = detect_language(rec["raw_description"])
        rec["job_id"]   = _job_id(rec["source"][:3] or "csj", rec["url"] or rec["job_title"] or "")
        rows.append(rec)
    return pd.DataFrame(rows, columns=SCHEMA)


def normalize_linkedin(records: list[dict]) -> pd.DataFrame:
    rows = []
    for r in records:
        rec = _empty_record()
        rec["job_title"]       = (r.get("job_title") or "").strip() or None
        rec["experience_level"]= (r.get("level") or "").strip() or None
        ey = r.get("required_years_experience", "")
        try:
            rec["experience_years"] = int(float(ey)) if ey not in ("", None) else None
        except (ValueError, TypeError):
            rec["experience_years"] = None
        rec["work_mode"]       = (r.get("location") or "").lower() or "unknown"
        rec["wilaya"]          = normalize_wilaya(r.get("wilaya"))
        rec["raw_description"] = r.get("job_description") or ""
        rec["source"]          = "linkedin"
        rec["url"]             = (r.get("url") or "").strip() or None
        rec["posted_date"]     = parse_iso_date(r.get("creation_date"))
        rec["end_date"]        = parse_iso_date(r.get("end_date"))
        rec["contract_type"]   = (r.get("contract_type") or "unknown").strip() or "unknown"
        rec["language"]        = detect_language(rec["raw_description"])
        rec["job_id"]          = _job_id("lin", rec["url"] or rec["job_title"] or "")
        rows.append(rec)
    return pd.DataFrame(rows, columns=SCHEMA)



# ─────────────────────────────────────────────────────────────────────────────
# CLEANING — operates on the unified DataFrame
# ─────────────────────────────────────────────────────────────────────────────

def deduplicate(df: pd.DataFrame, verbose: bool = True) -> pd.DataFrame:
    """Three-pass dedup, in order of confidence:
      1. By `job_id` — collapses the same scraper output that surfaces a
         job from multiple paths (e.g. emploitic 'Toutes' vs 'Pour toi').
      2. By URL — same URL means same posting.
      3. By (title, company, posted_month, source) for rows without URLs.
    """
    before = len(df)
    df1 = df.copy()

    # Pass 1 — job_id (only when non-empty)
    has_id = df1["job_id"].fillna("").str.strip().ne("")
    id_kept = df1[has_id].drop_duplicates(subset="job_id", keep="first")
    no_id   = df1[~has_id]
    df1 = pd.concat([id_kept, no_id], ignore_index=True)
    after_id = len(df1)

    # Pass 2 — URL (only when present and non-empty)
    has_url = df1["url"].fillna("").str.strip().ne("")
    url_kept = df1[has_url].drop_duplicates(subset="url", keep="first")
    no_url   = df1[~has_url]
    df1 = pd.concat([url_kept, no_url], ignore_index=True)
    after_url = len(df1)

    # Pass 3 — (title, company, year-month, source) for rows without URLs
    def _slug(x):
        if not isinstance(x, str): return ""
        return re.sub(r"\s+", " ", x.lower().strip())
    df1["_t"]  = df1["job_title"].apply(_slug)
    df1["_c"]  = df1["company"].apply(_slug)
    df1["_ym"] = df1["posted_date"].fillna("").astype(str).str[:7]
    df1 = df1.drop_duplicates(subset=["_t","_c","_ym","source"], keep="first")
    df1 = df1.drop(columns=["_t","_c","_ym"]).reset_index(drop=True)

    if verbose:
        print(f"   dedup: {before:,} -> {after_id:,} (job_id) -> {after_url:,} (url) -> {len(df1):,} (title+company+ym)")
    return df1


def drop_unusable(df: pd.DataFrame, verbose: bool = True) -> pd.DataFrame:
    """A row is unusable if it has no job_title AND no description.
    We KEEP rows missing wilaya — the enrich step can rescue many of them."""
    before = len(df)
    title_ok = df["job_title"].fillna("").str.strip().ne("")
    desc_ok  = df["raw_description"].fillna("").str.len().ge(20)
    df = df[title_ok | desc_ok].reset_index(drop=True)
    if verbose:
        print(f"   filter: dropped {before - len(df):,} rows with no title AND no description")
    return df


# ─────────────────────────────────────────────────────────────────────────────
# TOP-LEVEL ORCHESTRATION
# ─────────────────────────────────────────────────────────────────────────────

def merge_and_clean(verbose: bool = True) -> dict:
    """Load all 3 sources, normalize, clean, dedupe. Returns a dict with the
    per-source frames and the merged frame."""
    if verbose: print(f"== merge_clean: starting (raw dir: {RAW_DIR}) ==")

    if verbose: print("  [1/4] loading raw files ...")
    emp_raw = load_emploitic()
    cs_raw  = load_cs_jobs()
    ln_raw  = load_linkedin()
    new_raw = load_new_scrapers()
    if verbose:
        print(f"     emploitic (all files)  -> {len(emp_raw):>5} records")
        print(f"     cs_jobs (csv+json)     -> {len(cs_raw):>5} records (ouedkniss+telegram legacy)")
        print(f"     linkedin (raw+jobs)    -> {len(ln_raw):>5} records")
        for src_name, recs in new_raw.items():
            if recs:
                print(f"     {src_name+' (v2 scraper)':<22}-> {len(recs):>5} records")

    if verbose: print("  [2/4] normalizing to unified schema ...")
    emp = normalize_emploitic(emp_raw)
    cs  = normalize_cs_jobs(cs_raw)
    ln  = normalize_linkedin(ln_raw)
    # v2 scrapers — one DataFrame per source so we can write per-source CSVs.
    v2_frames = {
        name: normalize_new_scraper(recs, source=name)
        for name, recs in new_raw.items() if recs
    }

    # Split cs by source so the per-source CSV is useful
    cs_oued = cs[cs["source"] == "ouedkniss"].reset_index(drop=True)
    cs_tg   = cs[cs["source"] == "telegram"].reset_index(drop=True)
    if verbose:
        for label, frame in [("emploitic", emp), ("ouedkniss", cs_oued),
                              ("telegram", cs_tg), ("linkedin", ln)]:
            print(f"     {label:<14} {len(frame):>5} rows")
        for name, frame in v2_frames.items():
            print(f"     {name+' (v2)':<14} {len(frame):>5} rows")

    if verbose: print("  [3/4] cleaning + deduplicating ...")
    frames = [emp, cs_oued, cs_tg, ln] + [
        f for f in v2_frames.values() if len(f) > 0
    ]
    merged = pd.concat(frames, ignore_index=True)
    merged = drop_unusable(merged, verbose=verbose)
    merged = deduplicate(merged, verbose=verbose)

    if verbose: print(f"  [4/4] writing output files ...")
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    FINAL_DIR.mkdir(parents=True, exist_ok=True)
    emp.to_csv(PROCESSED_DIR / "emploitic_clean.csv", index=False, encoding="utf-8")
    cs_oued.to_csv(PROCESSED_DIR / "ouedkniss_clean.csv", index=False, encoding="utf-8")
    cs_tg.to_csv(PROCESSED_DIR / "telegram_clean.csv", index=False, encoding="utf-8")
    ln.to_csv(PROCESSED_DIR / "linkedin_clean.csv", index=False, encoding="utf-8")
    # v2 scrapers each get their own per-source CSV (only when non-empty).
    for name, frame in v2_frames.items():
        if len(frame) > 0:
            frame.to_csv(PROCESSED_DIR / f"{name}_v2_clean.csv",
                         index=False, encoding="utf-8")

    out_csv  = FINAL_DIR / "algeria_it_jobs_merged.csv"
    out_json = FINAL_DIR / "algeria_it_jobs_merged.json"
    merged.to_csv(out_csv, index=False, encoding="utf-8")
    merged.to_json(out_json, orient="records", indent=2, force_ascii=False, date_format="iso")
    if verbose:
        print(f"     -> {out_csv.relative_to(BASE_DIR)}")
        print(f"     -> {out_json.relative_to(BASE_DIR)}")
        print(f"== done. merged dataset: {len(merged):,} rows ==")

    out = {
        "emploitic": emp, "ouedkniss": cs_oued, "telegram": cs_tg,
        "linkedin": ln, "merged": merged,
    }
    out.update({f"{name}_v2": frame for name, frame in v2_frames.items()})
    return out


def summarize(df: pd.DataFrame) -> pd.DataFrame:
    """Build a one-row-per-column quality report.

    Robust to columns whose values are unhashable (e.g. the `skills` list
    column): we coerce non-scalar values to a hashable form before counting
    uniques.
    """
    rows = []
    for col in df.columns:
        s = df[col]
        non_null = s.notna() & (s.astype(str).str.strip().ne(""))
        try:
            uniques = s.nunique(dropna=True)
        except TypeError:
            uniques = s.dropna().apply(
                lambda v: tuple(v) if isinstance(v, list) else v
            ).nunique()
        rows.append({
            "column": col,
            "non_null_pct": round(non_null.mean() * 100, 1),
            "unique": uniques,
            "example": next((v for v in s.dropna().astype(str) if v.strip()), ""),
        })
    return pd.DataFrame(rows)


if __name__ == "__main__":
    result = merge_and_clean(verbose=True)
    print()
    print("Source breakdown of the merged set:")
    print(result["merged"]["source"].value_counts().to_string())
    print()
    print("Top wilayas:")
    print(result["merged"]["wilaya"].value_counts().head(10).to_string())
    sys.exit(0)
