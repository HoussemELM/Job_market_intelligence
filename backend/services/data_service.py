"""data_service - reads dashboard aggregates + projects enriched corpus into Job models."""
from __future__ import annotations

import json
import re
from datetime import date, datetime
from pathlib import Path
from typing import Any, Iterable, List, Optional

from schemas import (
    ContractType,
    ExperienceLevel,
    Job,
    JobCategory,
    WorkMode,
)

ROOT = Path(__file__).resolve().parents[2]
DASH_DIR = ROOT / "data" / "final" / "dashboard"
ENRICHED_PATH = ROOT / "data" / "final" / "algeria_it_jobs_enriched.json"
MERGED_PATH = ROOT / "data" / "final" / "algeria_it_jobs_merged.json"

_dashboard_cache: dict[str, Any] = {}
_enriched_jobs: list[Job] = []


_CATEGORY_PATTERNS: list[tuple[re.Pattern[str], JobCategory]] = [
    (re.compile(r"(data scien|machine learn|ml engin|ai engin|deep learn|nlp)", re.I), JobCategory.DATA_AI),
    (re.compile(r"(devops|sre|cloud|kubernet|docker|aws|azure|gcp engin)", re.I), JobCategory.DEVOPS_CLOUD),
    (re.compile(r"(security|cyber|pentest|soc analyst|infosec)", re.I), JobCategory.CYBERSECURITY),
    (re.compile(r"(mobile|android|ios|flutter|react native|swift)", re.I), JobCategory.MOBILE_DEVELOPMENT),
    (re.compile(r"(front[\s-]?end|backend|full[\s-]?stack|web|react|angular|vue|laravel|django|node)", re.I), JobCategory.WEB_DEVELOPMENT),
    (re.compile(r"(qa|tester|test engin|quality assur)", re.I), JobCategory.QA_TESTING),
    (re.compile(r"(ux|ui designer|product designer|product manager)", re.I), JobCategory.PRODUCT_DESIGN),
    (re.compile(r"(embed|firmware|hardware|electronic)", re.I), JobCategory.EMBEDDED_HARDWARE),
    (re.compile(r"(support|helpdesk|sysadmin|network admin|infrastructure tech)", re.I), JobCategory.IT_SUPPORT),
]


def _derive_category(title: Optional[str]) -> JobCategory:
    if not isinstance(title, str) or not title:
        return JobCategory.SOFTWARE_ENGINEERING
    for pat, cat in _CATEGORY_PATTERNS:
        if pat.search(title):
            return cat
    return JobCategory.SOFTWARE_ENGINEERING


def _normalise_work_mode(mode: Any) -> WorkMode:
    if not isinstance(mode, str):
        return WorkMode.ONSITE
    m = mode.strip().lower()
    if "remote" in m or "tele" in m:
        return WorkMode.REMOTE
    if "hybrid" in m or "hybride" in m:
        return WorkMode.HYBRID
    return WorkMode.ONSITE


def _normalise_contract(c: Any) -> ContractType:
    if not isinstance(c, str):
        return ContractType.CDI
    cl = c.strip().lower()
    if "stage" in cl or "intern" in cl:
        return ContractType.STAGE
    if "freelance" in cl or "independ" in cl or "consultant" in cl:
        return ContractType.FREELANCE
    if "alternance" in cl or "apprent" in cl:
        return ContractType.ALTERNANCE
    if "cdd" in cl or "fixed" in cl:
        return ContractType.CDD
    return ContractType.CDI


def _normalise_experience(level: Any, years: Any) -> Optional[ExperienceLevel]:
    if isinstance(level, str):
        l = level.strip().lower()
        if l in ("lead", "principal", "staff"):
            return ExperienceLevel.LEAD
        if l in ("senior", "sr"):
            return ExperienceLevel.SENIOR
        if l in ("mid", "midlevel", "mid-level", "intermediate", "confirmed", "confirme"):
            return ExperienceLevel.MID
        if l in ("junior", "jr", "entry", "trainee"):
            return ExperienceLevel.JUNIOR
    try:
        if years is None:
            return None
        y = float(years)
        if y >= 7: return ExperienceLevel.LEAD
        if y >= 4: return ExperienceLevel.SENIOR
        if y >= 2: return ExperienceLevel.MID
        if y >= 0: return ExperienceLevel.JUNIOR
    except (TypeError, ValueError):
        pass
    return None


def _normalise_experience_years(years: Any) -> Optional[float]:
    if years is None or years == "":
        return None
    try:
        return float(years)
    except (TypeError, ValueError):
        return None


def _normalise_posted_date(value: Any) -> str:
    if not value:
        return ""
    if isinstance(value, (date, datetime)):
        return value.strftime("%Y-%m-%d")
    s = str(value).strip()
    if not s:
        return ""
    s10 = s[:10]
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", s10):
        return s10
    try:
        return datetime.fromisoformat(s).strftime("%Y-%m-%d")
    except ValueError:
        return ""


def _coerce_skills(value: Any) -> list[str]:
    if isinstance(value, list):
        return [str(s) for s in value if s]
    if isinstance(value, str):
        s = value.strip()
        if not s or s.lower() in ("nan", "null", "none"):
            return []
        if s.startswith("[") and s.endswith("]"):
            try:
                parsed = json.loads(s)
                if isinstance(parsed, list):
                    return [str(x) for x in parsed if x]
            except json.JSONDecodeError:
                pass
        return [p.strip() for p in s.split(",") if p.strip()]
    return []


def _project(row: dict[str, Any], index: int) -> Job:
    title = (row.get("job_title") or "").strip() or "Untitled posting"
    raw_company = row.get("company")
    company = (str(raw_company).strip() if raw_company else "") or "Unknown"
    wilaya = (row.get("wilaya") or "").strip() or "Unknown"
    raw_desc = row.get("raw_description") or ""
    description = str(raw_desc).strip()[:500]
    return Job(
        id=str(row.get("job_id") or f"row_{index}"),
        title=title,
        category=_derive_category(title),
        company=company,
        wilaya=wilaya,
        work_mode=_normalise_work_mode(row.get("work_mode")),
        contract=_normalise_contract(row.get("contract_type")),
        experience=_normalise_experience(row.get("experience_level"), row.get("experience_years")) or ExperienceLevel.MID,
        experience_years=_normalise_experience_years(row.get("experience_years")),
        skills=_coerce_skills(row.get("skills")),
        description=description,
        source=str(row.get("source") or "unknown"),
        url=(str(row["url"]) if row.get("url") else None),
        posted_date=_normalise_posted_date(row.get("posted_date")),
        salary_min=None,
        salary_max=None,
    )


def _read_json_file(path: Path) -> Any:
    raw = path.read_bytes().replace(b"\x00", b"").strip()
    if not raw:
        return None
    return json.loads(raw.decode("utf-8"))


def _default_for(key: str) -> Any:
    if key == "kpi_summary":
        return {}
    return []


def warmup() -> None:
    _dashboard_cache.clear()
    _enriched_jobs.clear()
    if DASH_DIR.exists():
        for path in sorted(DASH_DIR.glob("*.json")):
            try:
                _dashboard_cache[path.stem] = _read_json_file(path) or _default_for(path.stem)
            except json.JSONDecodeError as e:
                print(f"[data_service] WARNING: {path.name} unreadable: {e}")
                _dashboard_cache[path.stem] = _default_for(path.stem)
        print(f"[data_service] Warmed {len(_dashboard_cache)} aggregate files.")
    else:
        print(f"[data_service] WARNING: {DASH_DIR} does not exist.")

    enriched_path = ENRICHED_PATH if ENRICHED_PATH.exists() else (
        MERGED_PATH if MERGED_PATH.exists() else None
    )
    if enriched_path is None:
        print(f"[data_service] WARNING: no enriched/merged dataset found.")
        return
    try:
        rows = _read_json_file(enriched_path) or []
        if not isinstance(rows, list):
            rows = [rows]
        for i, row in enumerate(rows):
            if not isinstance(row, dict):
                continue
            try:
                _enriched_jobs.append(_project(row, i))
            except Exception as e:
                print(f"[data_service] skip row {i}: {type(e).__name__}: {e}")
        print(f"[data_service] Loaded {len(_enriched_jobs):,} jobs from {enriched_path.name}.")
    except Exception as e:
        print(f"[data_service] FAILED to load {enriched_path.name}: {e}")


def get_dashboard_data(key: str) -> Any:
    if not _dashboard_cache:
        warmup()
    return _dashboard_cache.get(key, _default_for(key))


def kpi_summary():           return get_dashboard_data("kpi_summary")
def categories():            return get_dashboard_data("categories")
def skills():                return get_dashboard_data("skills")
def companies():             return get_dashboard_data("companies")
def locations():             return get_dashboard_data("locations")
def trends():                return get_dashboard_data("trends")
def heatmap():               return get_dashboard_data("heatmap")
def salaries():              return get_dashboard_data("salaries")
def experience_salaries():   return get_dashboard_data("experience_salaries")
def insights():              return get_dashboard_data("insights")


def get_enriched_jobs() -> list[Job]:
    if not _enriched_jobs:
        warmup()
    return _enriched_jobs


def total_jobs() -> int:
    return len(get_enriched_jobs())


def _split_csv(value: Optional[str]) -> list[str]:
    if not value:
        return []
    return [part.strip() for part in value.split(",") if part.strip()]


def _parse_iso_date(value: Optional[str]) -> Optional[date]:
    if not value:
        return None
    try:
        return datetime.fromisoformat(value).date()
    except ValueError:
        return None


def filter_jobs(
    jobs: Iterable[Job],
    *,
    search: Optional[str] = None,
    categories: Optional[List[str]] = None,
    work_modes: Optional[List[str]] = None,
    contracts: Optional[List[str]] = None,
    experience: Optional[List[str]] = None,
    skills: Optional[List[str]] = None,
    cities: Optional[List[str]] = None,
    companies: Optional[List[str]] = None,
    date_from: Optional[date] = None,
    date_to: Optional[date] = None,
) -> list[Job]:
    cats_set = {c.lower() for c in categories or []}
    modes_set = {m.lower() for m in work_modes or []}
    contracts_set = {c.lower() for c in contracts or []}
    exp_set = {e.lower() for e in experience or []}
    skills_set = {s.lower() for s in skills or []}
    cities_set = {c.lower() for c in cities or []}
    companies_set = {c.lower() for c in companies or []}
    needle = search.lower().strip() if search else ""

    out: list[Job] = []
    for j in jobs:
        if needle and not (
            needle in j.title.lower()
            or needle in j.company.lower()
            or needle in j.description.lower()
        ):
            continue
        if cats_set and j.category.value.lower() not in cats_set:
            continue
        if modes_set and j.work_mode.value.lower() not in modes_set:
            continue
        if contracts_set and j.contract.value.lower() not in contracts_set:
            continue
        if exp_set and j.experience.value.lower() not in exp_set:
            continue
        if skills_set:
            job_skills = {s.lower() for s in j.skills}
            if not (job_skills & skills_set):
                continue
        if cities_set and j.wilaya.lower() not in cities_set:
            continue
        if companies_set and j.company.lower() not in companies_set:
            continue
        if date_from or date_to:
            posted = _parse_iso_date(j.posted_date)
            if posted is None:
                continue
            if date_from and posted < date_from:
                continue
            if date_to and posted > date_to:
                continue
        out.append(j)
    return out
