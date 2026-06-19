"""
Tool-layer over the enriched corpus.

Pure functions that compute structured facts directly from the Job
models loaded by ``services/data_service.py``. They exist so the
chatbot can answer multi-step questions ("best company for a Data
Scientist") that pure dense retrieval cannot compose — the
``query_analyzer`` dispatches a user question to one of these
functions, the result is rendered into a synthetic ``[tool:computed]``
chunk, and that chunk is prepended to the LLM context. The LLM phrases
the final natural-language answer but the numbers come directly from
this module.
"""
from __future__ import annotations

from collections import Counter, defaultdict
from typing import Any, Optional

from schemas import JobCategory


def _jobs():
    # Local import to avoid circular load at startup.
    from services import data_service as ds
    return ds.get_enriched_jobs()


# ─── Top-employer rankings ──────────────────────────────────────────────────

def companies_for_role(role: JobCategory, limit: int = 10) -> list[dict[str, Any]]:
    """Top employers hiring for the given category."""
    by_company: dict[str, list] = defaultdict(list)
    for j in _jobs():
        if j.category != role:
            continue
        if not j.company or j.company.lower() in ("unknown", "entreprise anonyme"):
            continue
        by_company[j.company].append(j)

    ranked = sorted(by_company.items(), key=lambda kv: -len(kv[1]))[:limit]
    out: list[dict[str, Any]] = []
    for company, jobs in ranked:
        cities = Counter(j.wilaya for j in jobs if j.wilaya and j.wilaya != "Unknown")
        skills: Counter = Counter()
        for j in jobs:
            skills.update(s for s in j.skills if s)
        out.append({
            "company": company,
            "openings": len(jobs),
            "top_cities": [c for c, _ in cities.most_common(3)],
            "top_skills": [s for s, _ in skills.most_common(5)],
        })
    return out


def companies_for_skill(skill: str, limit: int = 10) -> list[dict[str, Any]]:
    """Top employers whose postings mention the given skill."""
    needle = skill.strip().lower()
    if not needle:
        return []
    by_company: Counter = Counter()
    skill_titles: dict[str, list[str]] = defaultdict(list)
    for j in _jobs():
        if not any(needle in (s or "").lower() for s in j.skills):
            continue
        if not j.company or j.company.lower() in ("unknown", "entreprise anonyme"):
            continue
        by_company[j.company] += 1
        if len(skill_titles[j.company]) < 3:
            skill_titles[j.company].append(j.title)
    return [
        {"company": c, "openings": n, "sample_titles": skill_titles[c][:3]}
        for c, n in by_company.most_common(limit)
    ]


# ─── Skill / city profiles per role ─────────────────────────────────────────

def skills_for_role(role: JobCategory, limit: int = 15) -> list[dict[str, Any]]:
    """Top skills demanded by postings in the given category."""
    skills: Counter = Counter()
    total = 0
    for j in _jobs():
        if j.category != role:
            continue
        total += 1
        skills.update(s for s in j.skills if s)
    if total == 0:
        return []
    return [
        {"skill": s, "count": n, "share": round(n / total, 3)}
        for s, n in skills.most_common(limit)
    ]


def cities_for_role(role: JobCategory, limit: int = 8) -> list[dict[str, Any]]:
    """Top wilayas hiring for the given category, with absolute counts."""
    cities: Counter = Counter()
    for j in _jobs():
        if j.category != role:
            continue
        if j.wilaya and j.wilaya != "Unknown":
            cities[j.wilaya] += 1
    total = sum(cities.values())
    return [
        {"wilaya": w, "openings": n,
         "share": round(n / total, 3) if total else 0.0}
        for w, n in cities.most_common(limit)
    ]


# ─── One-shot role summary ──────────────────────────────────────────────────

def role_summary(role: JobCategory) -> dict[str, Any]:
    """A complete profile of the given category."""
    matching = [j for j in _jobs() if j.category == role]
    n = len(matching)
    if n == 0:
        return {"role": role.value, "total_openings": 0, "note": "no postings in this category"}

    companies = Counter(
        j.company for j in matching
        if j.company and j.company.lower() not in ("unknown", "entreprise anonyme")
    )
    skills: Counter = Counter()
    for j in matching:
        skills.update(s for s in j.skills if s)
    cities = Counter(j.wilaya for j in matching if j.wilaya and j.wilaya != "Unknown")
    experience = Counter(j.experience.value for j in matching)
    contracts = Counter(j.contract.value for j in matching)
    work_modes = Counter(j.work_mode.value for j in matching)

    return {
        "role": role.value,
        "total_openings": n,
        "top_companies": [
            {"company": c, "openings": k} for c, k in companies.most_common(8)
        ],
        "top_skills": [
            {"skill": s, "count": k, "share": round(k / n, 3)}
            for s, k in skills.most_common(12)
        ],
        "top_cities": [
            {"wilaya": w, "openings": k} for w, k in cities.most_common(5)
        ],
        "experience_mix": dict(experience),
        "contract_mix": dict(contracts),
        "work_mode_mix": dict(work_modes),
    }


# ─── Cross-corpus aggregates (no role/skill slot) ───────────────────────────

def top_skills_overall(limit: int = 12) -> list[dict[str, Any]]:
    """Top in-demand skills across the entire corpus."""
    skills: Counter = Counter()
    n_total = 0
    for j in _jobs():
        n_total += 1
        skills.update(s for s in j.skills if s)
    if n_total == 0:
        return []
    return [
        {"skill": s, "count": n, "share": round(n / n_total, 3)}
        for s, n in skills.most_common(limit)
    ]


def salary_data_status() -> dict[str, Any]:
    """Return the coverage rate of salary data in the corpus.

    The enriched corpus does not carry salary fields — < 5% of public
    Algerian IT postings publish a salary band. This function exposes
    that gap so the chatbot can answer honestly rather than fabricating
    a number.
    """
    jobs = _jobs()
    n_total = len(jobs)
    n_with_salary = sum(
        1 for j in jobs
        if (getattr(j, "salary_min", None) is not None
            or getattr(j, "salary_max", None) is not None)
    )
    return {
        "total_jobs": n_total,
        "jobs_with_salary": n_with_salary,
        "coverage_pct": round(n_with_salary / max(n_total, 1) * 100, 2),
    }


# ─── Rendering helpers — output for [tool:computed] chunk ──────────────────
#
# Renderers lead with a "headline" sentence the LLM can quote verbatim
# as the first line of its answer, then provide the supporting list.

def render_companies_for_role(role: JobCategory, rows: list[dict]) -> str:
    if not rows:
        return f"No employers in the corpus posted explicitly for {role.value} roles."
    top = rows[0]
    headline = (
        f"HEADLINE: Based on the indexed corpus, the company with the most "
        f"openings for {role.value} is {top['company']} with "
        f"{top['openings']} opening(s)."
    )
    lines = [headline, "",
             f"Full ranking of top employers hiring for {role.value} "
             f"(count = openings in the corpus):"]
    for r in rows:
        cities = ", ".join(r["top_cities"]) if r["top_cities"] else "n/a"
        skills = ", ".join(r["top_skills"][:5]) if r["top_skills"] else "n/a"
        lines.append(
            f"- {r['company']}: {r['openings']} opening(s); cities: {cities}; "
            f"common skills: {skills}"
        )
    return "\n".join(lines)


def render_skills_for_role(role: JobCategory, rows: list[dict]) -> str:
    if not rows:
        return f"No skill data available for {role.value} postings."
    top = rows[0]
    headline = (
        f"HEADLINE: For {role.value} roles, the most-requested skill is "
        f"{top['skill']}, mentioned in {top['count']} postings "
        f"({top['share']*100:.1f}% of {role.value} jobs)."
    )
    lines = [headline, "",
             f"Top skills demanded for {role.value} roles "
             f"(share = fraction of postings in this category):"]
    for r in rows:
        lines.append(f"- {r['skill']}: {r['count']} postings ({r['share']*100:.1f}%)")
    return "\n".join(lines)


def render_cities_for_role(role: JobCategory, rows: list[dict]) -> str:
    if not rows:
        return f"No geo-tagged {role.value} postings in the corpus."
    top = rows[0]
    headline = (
        f"HEADLINE: The wilaya with the most {role.value} openings is "
        f"{top['wilaya']} with {top['openings']} posting(s) "
        f"({top['share']*100:.1f}% of geo-tagged {role.value} jobs)."
    )
    lines = [headline, "",
             f"Where {role.value} roles are most often posted (Algerian wilayas):"]
    for r in rows:
        lines.append(f"- {r['wilaya']}: {r['openings']} ({r['share']*100:.1f}%)")
    return "\n".join(lines)


def render_companies_for_skill(skill: str, rows: list[dict]) -> str:
    if not rows:
        return (f"No employers in the corpus explicitly list {skill} as a "
                f"required skill.")
    top = rows[0]
    headline = (
        f"HEADLINE: The company with the most {skill} openings in the corpus "
        f"is {top['company']} with {top['openings']} posting(s) mentioning "
        f"{skill}."
    )
    lines = [headline, "",
             f"Employers hiring for {skill} "
             f"(count = postings mentioning the skill):"]
    for r in rows:
        sample = " · ".join(r["sample_titles"][:2]) if r["sample_titles"] else ""
        suffix = f" — e.g. {sample}" if sample else ""
        lines.append(f"- {r['company']}: {r['openings']}{suffix}")
    return "\n".join(lines)


def render_role_summary(summary: dict) -> str:
    if summary.get("total_openings", 0) == 0:
        return summary.get("note", "no data")
    top_company = summary["top_companies"][0] if summary["top_companies"] else None
    top_skill   = summary["top_skills"][0]    if summary["top_skills"]    else None
    top_city    = summary["top_cities"][0]    if summary["top_cities"]    else None

    headline_parts = [
        f"HEADLINE: The {summary['role']} market in Algeria has "
        f"{summary['total_openings']} postings in the corpus."
    ]
    if top_company:
        headline_parts.append(
            f"Top employer: {top_company['company']} ({top_company['openings']})."
        )
    if top_skill:
        headline_parts.append(
            f"Top skill: {top_skill['skill']} "
            f"({top_skill['share']*100:.0f}%)."
        )
    if top_city:
        headline_parts.append(
            f"Top wilaya: {top_city['wilaya']} ({top_city['openings']})."
        )
    headline = " ".join(headline_parts)

    cos = "; ".join(
        f"{c['company']} ({c['openings']})" for c in summary["top_companies"][:5]
    )
    sks = ", ".join(
        f"{s['skill']} ({s['share']*100:.0f}%)" for s in summary["top_skills"][:8]
    )
    cts = ", ".join(
        f"{c['wilaya']} ({c['openings']})" for c in summary["top_cities"][:4]
    )
    return (
        f"{headline}\n\n"
        f"Role profile — {summary['role']} "
        f"(total: {summary['total_openings']} postings)\n"
        f"- Top employers: {cos}\n"
        f"- Top skills: {sks}\n"
        f"- Top wilayas: {cts}\n"
        f"- Experience mix: {summary['experience_mix']}\n"
        f"- Contract mix: {summary['contract_mix']}\n"
        f"- Work-mode mix: {summary['work_mode_mix']}"
    )


def render_top_skills_overall(rows: list[dict]) -> str:
    if not rows:
        return "No skill data available in the corpus."
    top = rows[0]
    headline = (
        f"HEADLINE: The most in-demand IT skill across the entire Algerian "
        f"corpus is {top['skill']}, mentioned in {top['count']} postings "
        f"({top['share']*100:.1f}% of all jobs)."
    )
    lines = [headline, "",
             "Top in-demand IT skills across the full corpus "
             "(share = fraction of all postings that mention the skill):"]
    for r in rows:
        lines.append(f"- {r['skill']}: {r['count']} postings ({r['share']*100:.1f}%)")
    return "\n".join(lines)


def render_salary_status(stats: dict) -> str:
    n_total = stats["total_jobs"]
    n_with  = stats["jobs_with_salary"]
    pct     = stats["coverage_pct"]
    if n_with == 0:
        return (
            f"HEADLINE: The Algerian IT job corpus does NOT contain salary "
            f"data. Out of {n_total:,} indexed postings, exactly 0 publish a "
            f"salary band ({pct}% coverage).\n\n"
            "Reason: fewer than ~5% of public Algerian IT advertisements "
            "publish a numeric salary range — it is a cultural and economic "
            "norm to discuss compensation privately during interviews. "
            "Because of this, the dashboard cannot rank companies by salary, "
            "and the chatbot must not invent a number. A community salary "
            "panel is identified as future work to fill this gap honestly."
        )
    return (
        f"HEADLINE: Only {n_with:,} of {n_total:,} postings include salary "
        f"info ({pct}% coverage) — too sparse to rank reliably.\n\n"
        "Any salary-based ranking from this corpus would be statistically "
        "unreliable. A community salary panel is identified as future work."
    )
