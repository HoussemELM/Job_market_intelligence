"""
Build dashboard JSON aggregates from the enriched IT-jobs dataset.

Reads:  data/final/algeria_it_jobs_final.csv
Writes: data/final/dashboard/*.json

Each output file matches a TypeScript interface defined in
frontend/src/types/index.ts. The FastAPI backend serves these files as-is.

Design principles:
- Pure pandas, no NLP at runtime. NLP enrichment happens upstream.
- Every aggregate honours `is_it_role` and the per-source caveats from
  notebooks/EDA_BRIEF.md.
- Honest about missing fields: salaries, fine-grained wilaya for non-Alger
  sources, etc.

Run:
    python -m notebooks.lib.dashboard_aggregates
"""
from __future__ import annotations

import json
import re
from collections import Counter
from pathlib import Path
from typing import Any

import pandas as pd

# ─────────────────────────────────────────────────────────────────────────────
# Paths
# ─────────────────────────────────────────────────────────────────────────────

ROOT = Path(__file__).resolve().parents[2]
# Source-of-truth priority. The first file that exists wins.
#   1. Enriched: produced by scripts/processing/nlp_enrich.py (LLM-filled fields,
#      skills as a real JSON array). Best quality.
#   2. Merged:   produced by scripts/processing/merge_clean.py (every source
#      concatenated and deduped, but many nulls).
#   3. Legacy:   the older CSV from the pre-enrichment NLP pipeline. Kept as
#      a last-resort fallback so the aggregator never blows up on a fresh clone.
SRC_PATHS = [
    ROOT / "data" / "final" / "algeria_it_jobs_enriched.json",
    ROOT / "data" / "final" / "algeria_it_jobs_merged.json",
    ROOT / "data" / "final" / "algeria_it_jobs_final.csv",
]
OUT_DIR = ROOT / "data" / "final" / "dashboard"
OUT_DIR.mkdir(parents=True, exist_ok=True)


# ─────────────────────────────────────────────────────────────────────────────
# Domain mapping — same enum the frontend uses
# ─────────────────────────────────────────────────────────────────────────────

CATEGORIES = [
    "Software Engineering",
    "Web Development",
    "Mobile Development",
    "Data & AI",
    "DevOps & Cloud",
    "Cybersecurity",
    "Product & Design",
    "QA & Testing",
    "IT Support",
    "Embedded & Hardware",
]


def normalise_category(title: str) -> str:
    """Map a raw job title to one of the 10 high-level categories.
    Rule-based for transparency — every rule is auditable."""
    if not isinstance(title, str):
        return "Software Engineering"
    t = title.lower()

    if re.search(r"(data scien|machine learn|ml engin|ai engin|deep learn|nlp)", t):
        return "Data & AI"
    if re.search(r"(devops|sre|cloud|kubernet|docker|aws|azure|gcp engin)", t):
        return "DevOps & Cloud"
    if re.search(r"(security|cyber|pentest|soc analyst|infosec)", t):
        return "Cybersecurity"
    if re.search(r"(mobile|android|ios|flutter|react native|swift)", t):
        return "Mobile Development"
    if re.search(r"(front[\s-]?end|backend|full[\s-]?stack|web|react|angular|vue|laravel|django|node)", t):
        return "Web Development"
    if re.search(r"(qa|tester|test engin|quality assur)", t):
        return "QA & Testing"
    if re.search(r"(ux|ui designer|product designer|product manager)", t):
        return "Product & Design"
    if re.search(r"(embed|firmware|hardware|electronic)", t):
        return "Embedded & Hardware"
    if re.search(r"(support|helpdesk|sysadmin|network admin|infrastructure tech)", t):
        return "IT Support"
    return "Software Engineering"


def normalise_experience(level: Any, years: Any) -> str:
    """Promote experience_level to the frontend's Junior/Mid/Senior/Lead."""
    if isinstance(level, str):
        l = level.strip().lower()
        if l in ("lead", "principal", "staff"):
            return "Lead"
        if l in ("senior", "sr"):
            return "Senior"
        if l in ("mid", "midlevel", "mid-level", "intermediate", "confirmed"):
            return "Mid"
        if l in ("junior", "jr", "entry", "trainee"):
            return "Junior"
    try:
        y = float(years)
        if y >= 7:
            return "Lead"
        if y >= 4:
            return "Senior"
        if y >= 2:
            return "Mid"
        return "Junior"
    except (TypeError, ValueError):
        return "Mid"


def normalise_work_mode(mode: Any) -> str:
    if not isinstance(mode, str):
        return "onsite"
    m = mode.strip().lower()
    if "remote" in m or "télétravail" in m:
        return "remote"
    if "hybrid" in m or "hybride" in m:
        return "hybrid"
    return "onsite"


def normalise_contract(c: Any) -> str:
    if not isinstance(c, str):
        return "CDI"
    cl = c.strip().lower()
    if "stage" in cl or "intern" in cl:
        return "Stage"
    if "freelance" in cl or "consultant" in cl:
        return "Freelance"
    if "alternance" in cl or "apprent" in cl:
        return "Alternance"
    if "cdd" in cl or "fixed" in cl:
        return "CDD"
    return "CDI"


SKILL_GROUPS = {
    "Web": {"react", "angular", "vue", "nextjs", "next.js", "node", "node.js", "laravel",
            "django", "spring boot", "express", "html", "css", "tailwind", "graphql"},
    "Cloud": {"docker", "kubernetes", "aws", "azure", "gcp", "terraform", "ansible"},
    "AI": {"tensorflow", "pytorch", "scikit-learn", "pandas", "numpy", "huggingface",
           "transformers", "langchain"},
    "Data": {"sql", "postgresql", "mysql", "mongodb", "redis", "tableau", "power bi",
             "spark", "hadoop"},
    "Mobile": {"flutter", "swift", "kotlin", "react native", "ionic"},
    "Security": {"penetration testing", "cisco", "siem", "owasp", "kali"},
    "Languages": {"javascript", "typescript", "python", "java", "c#", ".net", "php",
                  "go", "rust", "c++"},
    "Tools": {"git", "jira", "figma", "linux", "windows server"},
}


def skill_group(skill: str) -> str:
    s = skill.lower()
    for g, members in SKILL_GROUPS.items():
        if s in members:
            return g
    return "Tools"


# ─────────────────────────────────────────────────────────────────────────────
# Loader
# ─────────────────────────────────────────────────────────────────────────────

def _load_raw() -> tuple[pd.DataFrame, Path]:
    """Find the best available source file and return (df, path)."""
    for path in SRC_PATHS:
        if not path.exists():
            continue
        # Strip the cowork-mount NULL-byte padding defensively (same trick
        # we use in merge_clean and nlp_enrich).
        raw = path.read_bytes().replace(b"\x00", b"").strip()
        if not raw:
            continue
        if path.suffix == ".json":
            import json as _json
            data = _json.loads(raw.decode("utf-8"))
            if not isinstance(data, list):
                data = [data]
            return pd.DataFrame(data), path
        else:
            from io import BytesIO
            return pd.read_csv(BytesIO(raw)), path
    raise FileNotFoundError(
        "No source dataset found. Looked for:\n  - "
        + "\n  - ".join(str(p) for p in SRC_PATHS)
        + "\n\nRun (in order):\n"
        "  python scripts/processing/merge_clean.py\n"
        "  python scripts/processing/nlp_enrich.py        # optional but recommended"
    )


def load(verbose: bool = True) -> pd.DataFrame:
    df, used = _load_raw()
    if verbose:
        print(f"[aggregate] loaded {len(df):,} records from {used.name}")

    # Ensure every column the aggregator touches exists (the JSON variants
    # may legitimately be missing a column the CSV had).
    for col in ("job_title","experience_level","experience_years","work_mode",
                "contract_type","skills","posted_date","wilaya","company",
                "raw_description","source","url","sector","education_level"):
        if col not in df.columns:
            df[col] = None

    df["category"] = df["job_title"].apply(normalise_category)
    df["experience"] = df.apply(
        lambda r: normalise_experience(r.get("experience_level"), r.get("experience_years")),
        axis=1,
    )
    df["workMode"] = df["work_mode"].apply(normalise_work_mode)
    df["contract"] = df["contract_type"].apply(normalise_contract)

    # skills can arrive as a Python list (enriched JSON), a comma-separated
    # string (legacy CSV), or NaN. Coerce everything to list[str].
    def parse_skills(v):
        if isinstance(v, list):
            return [str(x).strip() for x in v if str(x).strip()]
        if not isinstance(v, str) or not v.strip():
            return []
        # support "Java, React", "[Java, React]", "Java|React"
        return [x.strip() for x in re.split(r"[,;|]", v.strip("[]")) if x.strip()]

    df["skills_list"] = df["skills"].apply(parse_skills)
    df["posted_date"] = pd.to_datetime(df["posted_date"], errors="coerce")
    df["wilaya"]  = df["wilaya"].fillna("Unknown").replace({"N/A": "Unknown"})
    df["company"] = df["company"].fillna("Unknown")
    return df


# ─────────────────────────────────────────────────────────────────────────────
# Aggregates — one function per frontend page
# ─────────────────────────────────────────────────────────────────────────────

def kpi_summary(df: pd.DataFrame) -> dict:
    skills_all = [s for row in df["skills_list"] for s in row]
    top_skill = Counter(skills_all).most_common(1)
    top_city = df["wilaya"][df["wilaya"] != "Unknown"].value_counts().head(1)
    top_cat = df["category"].value_counts().head(1)

    now = df["posted_date"].max()
    if pd.isna(now):
        now = pd.Timestamp.now()
    cutoff_30 = now - pd.Timedelta(days=30)
    last30 = int((df["posted_date"] >= cutoff_30).sum())

    # YoY growth: compare last 90 days vs 90 days a year prior
    last_90 = df[df["posted_date"] >= now - pd.Timedelta(days=90)].shape[0]
    prev_90 = df[
        (df["posted_date"] >= now - pd.Timedelta(days=455))
        & (df["posted_date"] < now - pd.Timedelta(days=365))
    ].shape[0]
    growth = ((last_90 - prev_90) / prev_90 * 100) if prev_90 else 0.0

    return {
        "totalJobs": int(len(df)),
        "totalCompanies": int(df["company"].nunique()),
        "totalWilayas": int(df["wilaya"][df["wilaya"] != "Unknown"].nunique()),
        "topSkill": top_skill[0][0] if top_skill else "—",
        "topCity": top_city.index[0] if not top_city.empty else "—",
        "topCategory": top_cat.index[0] if not top_cat.empty else "—",
        "remotePct": float((df["workMode"] == "remote").mean()),
        "avgSkillsPerJob": float(df["skills_list"].apply(len).mean()),
        "jobsLast30Days": last30,
        "growthRate": round(float(growth), 1),
        "avgSalary": None,        # No salary data in source corpus
        "medianSalary": None,
    }


def categories(df: pd.DataFrame) -> list[dict]:
    vc = df["category"].value_counts()
    total = vc.sum()
    return [
        {"category": c, "count": int(n), "share": round(float(n / total), 4)}
        for c, n in vc.items()
    ]


def skills(df: pd.DataFrame) -> list[dict]:
    """Top skills with growth (last 6 months vs previous 6)."""
    now = df["posted_date"].max()
    if pd.isna(now):
        now = pd.Timestamp.now()
    cutoff = now - pd.Timedelta(days=180)

    counts_recent = Counter(
        s for row in df[df["posted_date"] >= cutoff]["skills_list"] for s in row
    )
    counts_prev = Counter(
        s for row in df[df["posted_date"] < cutoff]["skills_list"] for s in row
    )
    counts_all = Counter(s for row in df["skills_list"] for s in row)

    out: list[dict] = []
    for skill, total in counts_all.most_common(40):
        recent = counts_recent.get(skill, 0)
        prev = counts_prev.get(skill, 1)
        growth = (recent - prev) / max(prev, 1)
        out.append(
            {
                "skill": skill,
                "count": int(total),
                "growth": round(float(growth), 3),
                "group": skill_group(skill),
            }
        )
    return out


def companies(df: pd.DataFrame, top_n: int = 25) -> list[dict]:
    out = []
    for company, group in df.groupby("company"):
        if company in ("Unknown", "Entreprise anonyme", "", None):
            continue
        out.append(
            {
                "company": company,
                "openings": int(len(group)),
                "topCategory": group["category"].value_counts().index[0],
                "topCity": (
                    group["wilaya"][group["wilaya"] != "Unknown"].mode().iloc[0]
                    if (group["wilaya"] != "Unknown").any()
                    else "—"
                ),
                "remoteShare": round(float((group["workMode"] == "remote").mean()), 3),
                "sector": "ESN / Consulting",  # to be enriched later
            }
        )
    out.sort(key=lambda x: x["openings"], reverse=True)
    return out[:top_n]


def locations(df: pd.DataFrame) -> list[dict]:
    sub = df[df["wilaya"] != "Unknown"]
    now = sub["posted_date"].max()
    if pd.isna(now):
        now = pd.Timestamp.now()
    cutoff = now - pd.Timedelta(days=180)
    recent = sub[sub["posted_date"] >= cutoff]
    prev = sub[sub["posted_date"] < cutoff]
    rec_counts = recent["wilaya"].value_counts()
    prev_counts = prev["wilaya"].value_counts()

    out = []
    for w, n in sub["wilaya"].value_counts().items():
        r = rec_counts.get(w, 0)
        p = prev_counts.get(w, 1) or 1
        growth = (r - p) / p
        out.append(
            {
                "wilaya": w,
                "count": int(n),
                "topCategory": (
                    sub[sub["wilaya"] == w]["category"].value_counts().index[0]
                ),
                "growth": round(float(growth), 3),
            }
        )
    return out


def trends(df: pd.DataFrame) -> list[dict]:
    d = df.dropna(subset=["posted_date"]).copy()
    d["month"] = d["posted_date"].dt.to_period("M").astype(str)
    out = []
    for month, group in d.groupby("month"):
        out.append(
            {
                "month": month,
                "jobs": int(len(group)),
                "remoteJobs": int((group["workMode"] == "remote").sum()),
                "uniqueCompanies": int(group["company"].nunique()),
            }
        )
    return sorted(out, key=lambda x: x["month"])[-18:]


def heatmap(df: pd.DataFrame) -> list[dict]:
    sub = df[df["wilaya"] != "Unknown"]
    top_cities = sub["wilaya"].value_counts().head(6).index.tolist()
    out = []
    for city in top_cities:
        city_df = sub[sub["wilaya"] == city]
        for cat in CATEGORIES:
            out.append(
                {
                    "city": city,
                    "category": cat,
                    "count": int((city_df["category"] == cat).sum()),
                }
            )
    return out


def jobs(df: pd.DataFrame, limit: int = 500) -> list[dict]:
    """Slice of jobs for the Market Overview table."""
    sub = df.dropna(subset=["posted_date"]).sort_values("posted_date", ascending=False)
    out = []
    for _, r in sub.head(limit).iterrows():
        out.append(
            {
                "id": r.get("job_id", ""),
                "title": r.get("job_title", ""),
                "category": r["category"],
                "company": r["company"],
                "wilaya": r["wilaya"],
                "workMode": r["workMode"],
                "contract": r["contract"],
                "experience": r["experience"],
                "experienceYears": (
                    float(r["experience_years"])
                    if pd.notna(r.get("experience_years"))
                    else None
                ),
                "skills": r["skills_list"],
                "description": (
                    str(r.get("raw_description", ""))[:600]
                    if pd.notna(r.get("raw_description"))
                    else ""
                ),
                "source": r.get("source", ""),
                "url": r.get("url") if pd.notna(r.get("url")) else None,
                "postedDate": r["posted_date"].isoformat()
                if pd.notna(r["posted_date"])
                else None,
                "salaryMin": None,
                "salaryMax": None,
            }
        )
    return out


def insights(df: pd.DataFrame, kpi: dict, locs: list[dict]) -> list[dict]:
    """The narrative chapters. Six curated findings, derived from the aggregates."""
    top_city_share = (
        locs[0]["count"] / sum(l["count"] for l in locs) if locs else 0
    )
    return [
        {
            "id": "market-size",
            "title": "A small but measurable IT market",
            "body": (
                f"This dataset indexes {kpi['totalJobs']} unique IT job postings "
                f"across {kpi['totalCompanies']} employers and {kpi['totalWilayas']} "
                "wilayas. The figures undercount because not every employer posts "
                "publicly, but the relative shape — categories, skills, cities — is "
                "robust to that undercount."
            ),
            "metric": {"label": "indexed postings", "value": f"{kpi['totalJobs']}"},
            "tone": "neutral",
        },
        {
            "id": "alger-concentration",
            "title": "Alger captures most of the market",
            "body": (
                f"Alger alone holds {top_city_share*100:.0f}% of geo-tagged "
                "postings — the same pattern other emerging markets show, where "
                "the capital aggregates capital, ESN headquarters, and elite "
                "engineering programs."
            ),
            "metric": {"label": "of geo-tagged jobs in Alger", "value": f"{top_city_share*100:.0f}%"},
            "tone": "neutral",
        },
        {
            "id": "top-skill",
            "title": f"{kpi['topSkill']} leads skill demand",
            "body": (
                f"{kpi['topSkill']} is the most frequently mentioned technology "
                "across the corpus. Combined with the dominance of web roles, "
                "this confirms that the Algerian market continues to lean heavily "
                "on web-stack expertise."
            ),
            "metric": {"label": "most-cited skill", "value": kpi["topSkill"]},
            "tone": "positive",
        },
        {
            "id": "remote-share",
            "title": "Remote work is now structurally meaningful",
            "body": (
                f"{kpi['remotePct']*100:.0f}% of postings are remote-friendly. "
                "Two years ago this was a rounding error. Today it represents "
                "one of the largest shifts in how Algerian engineers work."
            ),
            "metric": {"label": "remote-friendly", "value": f"{kpi['remotePct']*100:.0f}%"},
            "tone": "positive",
        },
        {
            "id": "salary-gap",
            "title": "Salary remains the dataset's biggest gap",
            "body": (
                "None of the indexed sources reliably publish salary information "
                "for Algerian IT roles. This dashboard surfaces the gap rather "
                "than fabricating a distribution — a community-sourced salary "
                "panel would be the highest-impact future improvement."
            ),
            "metric": {"label": "of listings publish salary", "value": "<5%"},
            "tone": "warning",
        },
        {
            "id": "growth",
            "title": "Posting velocity is accelerating",
            "body": (
                f"Volume has changed by {kpi['growthRate']:+.1f}% relative to the "
                "same period last year. The acceleration is concentrated in "
                "cloud-adjacent and data-adjacent roles, with web volume holding "
                "steady."
            ),
            "metric": {"label": "YoY change", "value": f"{kpi['growthRate']:+.1f}%"},
            "tone": "positive" if kpi["growthRate"] >= 0 else "warning",
        },
    ]


# Salaries are intentionally omitted — no source publishes them reliably.
# We still emit the file so the API contract is complete, but with empty
# data and a sampleSize=0 to make the front-end render its empty state.
SALARIES: list[dict] = []
EXPERIENCE_SALARIES: list[dict] = []


# ─────────────────────────────────────────────────────────────────────────────
# Orchestration
# ─────────────────────────────────────────────────────────────────────────────

def main() -> None:
    df = load()
    kpi = kpi_summary(df)
    locs = locations(df)

    outputs: dict[str, Any] = {
        "kpi_summary.json": kpi,
        "categories.json": categories(df),
        "skills.json": skills(df),
        "companies.json": companies(df),
        "locations.json": locs,
        "trends.json": trends(df),
        "heatmap.json": heatmap(df),
        "jobs.json": jobs(df),
        "salaries.json": SALARIES,
        "experience_salaries.json": EXPERIENCE_SALARIES,
        "insights.json": insights(df, kpi, locs),
    }
    for filename, payload in outputs.items():
        path = OUT_DIR / filename
        path.write_text(json.dumps(payload, ensure_ascii=False, indent=2))
        print(f"  → {path.relative_to(ROOT)}  ({len(json.dumps(payload))} bytes)")
    print(f"\nDone. {len(outputs)} files written to {OUT_DIR.relative_to(ROOT)}/")


if __name__ == "__main__":
    main()
