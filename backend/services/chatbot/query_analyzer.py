"""
Intent + slot extraction for advisor-style queries.

The original RAG pipeline answers descriptive questions ("what are the
top skills?") well. It struggles on compositional questions that
require *filtering then ranking*, e.g.:

    "give me the best company to work as a Data Scientist"
    "what skills do I need to become a DevOps engineer?"
    "where should I look for a junior mobile job?"

This module pattern-matches such questions, identifies the role they
refer to (Data Scientist → Data & AI), and tells the dispatcher which
``corpus_tools`` function to invoke. The result is wrapped as a
synthetic ``[tool:computed]`` chunk and prepended to the LLM context.

Design goals:
- Cheap (regex only — no extra LLM call).
- Returns ``None`` for purely descriptive questions, so existing RAG
  behaviour is preserved.
- Multilingual-friendly: matches both English and casual French/Arabic
  phrasings of common job titles.
"""
from __future__ import annotations

import re
from typing import Optional

from schemas import JobCategory


# ─── Role → JobCategory synonyms ────────────────────────────────────────────

# Order matters — longer phrases first so "ml engineer" matches before "engineer".
ROLE_SYNONYMS: list[tuple[str, JobCategory]] = [
    # Data & AI
    ("machine learning engineer", JobCategory.DATA_AI),
    ("ml engineer",               JobCategory.DATA_AI),
    ("ai engineer",               JobCategory.DATA_AI),
    ("data scientist",            JobCategory.DATA_AI),
    ("data engineer",             JobCategory.DATA_AI),
    ("data analyst",              JobCategory.DATA_AI),
    ("nlp engineer",              JobCategory.DATA_AI),
    ("deep learning engineer",    JobCategory.DATA_AI),
    # Web Development
    ("full stack developer",      JobCategory.WEB_DEVELOPMENT),
    ("fullstack developer",       JobCategory.WEB_DEVELOPMENT),
    ("frontend developer",        JobCategory.WEB_DEVELOPMENT),
    ("front-end developer",       JobCategory.WEB_DEVELOPMENT),
    ("backend developer",         JobCategory.WEB_DEVELOPMENT),
    ("back-end developer",        JobCategory.WEB_DEVELOPMENT),
    ("web developer",             JobCategory.WEB_DEVELOPMENT),
    ("php developer",             JobCategory.WEB_DEVELOPMENT),
    ("laravel developer",         JobCategory.WEB_DEVELOPMENT),
    ("react developer",           JobCategory.WEB_DEVELOPMENT),
    ("angular developer",         JobCategory.WEB_DEVELOPMENT),
    ("vue developer",             JobCategory.WEB_DEVELOPMENT),
    ("node developer",            JobCategory.WEB_DEVELOPMENT),
    # DevOps & Cloud  (+ skill-flavoured role aliases)
    ("devops engineer",           JobCategory.DEVOPS_CLOUD),
    ("cloud engineer",            JobCategory.DEVOPS_CLOUD),
    ("aws engineer",              JobCategory.DEVOPS_CLOUD),
    ("azure engineer",            JobCategory.DEVOPS_CLOUD),
    ("gcp engineer",              JobCategory.DEVOPS_CLOUD),
    ("site reliability engineer", JobCategory.DEVOPS_CLOUD),
    ("sre",                       JobCategory.DEVOPS_CLOUD),
    ("kubernetes engineer",       JobCategory.DEVOPS_CLOUD),
    # Cybersecurity
    ("security engineer",         JobCategory.CYBERSECURITY),
    ("cybersecurity engineer",    JobCategory.CYBERSECURITY),
    ("cyber security engineer",   JobCategory.CYBERSECURITY),
    ("penetration tester",        JobCategory.CYBERSECURITY),
    ("pentester",                 JobCategory.CYBERSECURITY),
    ("soc analyst",               JobCategory.CYBERSECURITY),
    # Mobile
    ("mobile developer",          JobCategory.MOBILE_DEVELOPMENT),
    ("android developer",         JobCategory.MOBILE_DEVELOPMENT),
    ("ios developer",             JobCategory.MOBILE_DEVELOPMENT),
    ("flutter developer",         JobCategory.MOBILE_DEVELOPMENT),
    ("react native developer",    JobCategory.MOBILE_DEVELOPMENT),
    # QA & Testing
    ("qa engineer",               JobCategory.QA_TESTING),
    ("test engineer",             JobCategory.QA_TESTING),
    ("quality assurance engineer", JobCategory.QA_TESTING),
    ("automation tester",         JobCategory.QA_TESTING),
    # Product & Design
    ("product manager",           JobCategory.PRODUCT_DESIGN),
    ("ux designer",               JobCategory.PRODUCT_DESIGN),
    ("ui designer",               JobCategory.PRODUCT_DESIGN),
    ("product designer",          JobCategory.PRODUCT_DESIGN),
    # Embedded & Hardware
    ("embedded engineer",         JobCategory.EMBEDDED_HARDWARE),
    ("firmware engineer",         JobCategory.EMBEDDED_HARDWARE),
    ("hardware engineer",         JobCategory.EMBEDDED_HARDWARE),
    # IT Support
    ("system administrator",      JobCategory.IT_SUPPORT),
    ("network administrator",     JobCategory.IT_SUPPORT),
    ("helpdesk technician",       JobCategory.IT_SUPPORT),
    ("it support",                JobCategory.IT_SUPPORT),
    ("sysadmin",                  JobCategory.IT_SUPPORT),
    # Fallback: bare category names
    ("data and ai",               JobCategory.DATA_AI),
    ("data & ai",                 JobCategory.DATA_AI),
    ("devops",                    JobCategory.DEVOPS_CLOUD),
    ("cybersecurity",             JobCategory.CYBERSECURITY),
    ("web development",           JobCategory.WEB_DEVELOPMENT),
    ("mobile development",        JobCategory.MOBILE_DEVELOPMENT),
]


def detect_role(text: str) -> Optional[JobCategory]:
    """Return the first JobCategory whose synonym appears in `text`."""
    if not text:
        return None
    low = text.lower()
    for phrase, cat in ROLE_SYNONYMS:
        if phrase in low:
            return cat
    return None


# ─── Skill mention (for "companies hiring for Python") ──────────────────────

# Light overlap with skill_filter.CANONICAL_SKILLS — but we only need the
# names for slot extraction, not the aliases.
ADVISOR_SKILLS = [
    "python", "java", "javascript", "typescript", "react", "angular", "vue",
    "node", "node.js", "django", "laravel", "spring boot", "php", "c#", ".net",
    "go", "rust", "c++", "docker", "kubernetes", "aws", "azure", "gcp",
    "terraform", "ansible", "tensorflow", "pytorch", "scikit-learn", "pandas",
    "sql", "postgresql", "mongodb", "redis", "spark", "hadoop", "tableau",
    "power bi", "flutter", "swift", "kotlin", "siem", "owasp", "kali", "git",
]


def detect_skill(text: str) -> Optional[str]:
    if not text:
        return None
    low = text.lower()
    # Match longer skill names first so "node.js" beats "node".
    for s in sorted(ADVISOR_SKILLS, key=len, reverse=True):
        # word-boundary, but also accept skill at start/end of phrase
        pat = re.compile(rf"(?<!\w){re.escape(s)}(?!\w)", re.IGNORECASE)
        if pat.search(low):
            return s
    return None


# ─── Intent patterns ────────────────────────────────────────────────────────

# Order of checks inside analyze() matters more than these patterns: the
# location intent runs FIRST when "where/which wilaya" appears so questions
# like "where should I apply as a mobile dev?" return cities, not a best-
# company answer.

_CITIES_FOR_ROLE = [
    # "where should I (apply|look|work)..."  /  "where do I find..."
    r"\bwhere\b.*\b(?:apply|look|find|work|hir|search)",
    r"\bwhere\b.*\b(?:should|can|could|do)\s+i\b",
    # "in which (Algerian)? (city|wilaya|region)" — allow words in between
    r"\bin which\b(?:\s+\w+){0,3}\s+(?:city|cities|wilaya|wilayas|region)\b",
    r"\bwhich\b(?:\s+\w+){0,3}\s+(?:city|cities|wilaya|wilayas)\b",
    r"\bbest (?:city|cities|wilaya|wilayas|region|location)\b",
    r"\b(?:locations?|cities|wilayas)\b.*\b(?:for|to)\b",
]

# Strong patterns: the user EXPLICITLY mentions company/employer/workplace.
# These should win over _CITIES_FOR_ROLE so "best company where I can
# work as a Data Scientist" returns a company list, not a wilaya list.
_BEST_COMPANY_STRONG = [
    r"\b(?:best|good|top|recommended) (?:compan|employer|workplace|place)",
    r"\b(?:what compan|which compan).*\b(?:work|apply|hir)",
    r"\bcompan(?:y|ies) (?:that )?hir",
    r"\bemployer(?:s)? hir",
]
# Weak patterns: no explicit "company" mention. These lose to
# _CITIES_FOR_ROLE so "where should I apply as a mobile dev?" returns
# a wilaya list, not a company list.
_BEST_COMPANY_WEAK = [
    r"\b(?:chance|chances?) (?:of|to) (?:get|work|find)",
    r"\b(?:should|could|can) i (?:work|apply)",
    r"\bhiring (?:as|for) (?:a )?",
]
# Back-compat alias for any older code path that imports the symbol.
_BEST_COMPANY_FOR_ROLE = _BEST_COMPANY_STRONG + _BEST_COMPANY_WEAK

_SKILLS_FOR_ROLE = [
    r"\bwhat skills?\b.*(?:need|required|are)",
    r"\bskills?\b.*(?:to be|for being|to become|for a)",
    r"\b(?:technologies|stack)\b.*\b(?:need|required|for)",
    r"\bwhat (?:do i|should i) (?:learn|study)\b",
]

_COMPANIES_FOR_SKILL = [
    r"\b(?:who|what compan|which compan)(?:y|ies)?\b.*\b(?:use|need|require|hir|look)",
    r"\bcompan(?:y|ies) (?:using|hiring for|that use|that need|that work with|are hiring)",
    r"\bemployer(?:s)? (?:using|hiring for|that use|that need|that work with|are hiring)",
]

_ROLE_SUMMARY = [
    r"\b(?:tell me about|overview|summary|profile|details? on)\b",
    r"\bhow (?:big|large) is\b",
    r"\bwhat (?:is the|are the) (?:state|status|outlook)\b",
]

# ── Two new intents that have no role/skill slot ────────────────────────────

_MOST_DEMANDED_SKILLS = [
    r"\b(?:most|top|highly|in)[\s-]?(?:demand|demanded|popular|requested|sought)\b.*\bskills?\b",
    r"\bskills?\b.*\b(?:most|top|highly|in)[\s-]?(?:demand|demanded|popular|requested|sought)\b",
    r"\b(?:hot|trending|rising|hottest) skills?\b",
    r"\b(?:which|what) (?:it )?skills?\b.*\b(?:hot|hire|demand|popular|trend|need|require)",
    r"\bwhat skills?\b.*\b(?:demand|trend|popular|hot|hiring)\b",
    r"\btop \d* ?skills?\b",
]

_SALARY_INFO = [
    r"\b(?:salary|salaries|salaire|wage|wages|pay|paying|paid|earning|earnings|compensation)\b",
    r"\bhow much\b.*\b(?:earn|pay|paid|make)\b",
    r"\b(?:highest|lowest|best)[- ]?paying\b",
    r"\bcompan(?:y|ies)?\b.*\bpays?\b",
    r"\bwhich compan(?:y|ies)?\b.*\b(?:salary|pay)\b",
]


def _any_match(patterns: list[str], text: str) -> bool:
    return any(re.search(p, text, re.IGNORECASE) for p in patterns)


# ─── Public entry point ─────────────────────────────────────────────────────

def analyze(question: str) -> Optional[dict]:
    """Detect a structured intent and return enough info to dispatch.

    Possible return shapes (all dicts have ``intent``):
        {intent: 'best_company_for_role',  role: JobCategory}
        {intent: 'skills_for_role',        role: JobCategory}
        {intent: 'cities_for_role',        role: JobCategory}
        {intent: 'role_summary',           role: JobCategory}
        {intent: 'companies_for_skill',    skill: str}
        {intent: 'most_demanded_skills'}
        {intent: 'salary_info'}
    Returns ``None`` for purely descriptive / unmatched questions so the
    caller falls through to pure RAG.

    Priority order is deliberate:
        1. Salary — always wins (corpus has no salary data, the tool
           answers honestly).
        2. Skill + "companies hiring" — even if a role is also detected,
           the skill is more specific (e.g. "companies hiring AWS
           engineers" wants companies_for_skill('aws'), not all DevOps
           employers).
        3. Role-specific intents — when a role is present, cities/best/
           skills/summary win over the market-wide "most_demanded_skills"
           pattern. This stops "what skills do I need to be a DevOps
           engineer" from misrouting to a generic top-skills list.
        4. Market-wide "most_demanded_skills" — only fires when no role
           and no skill are mentioned.
    """
    if not question:
        return None
    q = question.strip()
    role = detect_role(q)
    skill = detect_skill(q)

    # 1) Salary — always wins
    if _any_match(_SALARY_INFO, q):
        return {"intent": "salary_info"}

    # 2) Skill + "companies hiring" — specific skill beats generic role
    if skill and _any_match(_COMPANIES_FOR_SKILL, q):
        return {"intent": "companies_for_skill", "skill": skill}

    # 3) Role-specific intents. Order matters:
    #    a) STRONG best_company (user explicitly says "company") — wins
    #       over cities so "best company where I can work as a Data
    #       Scientist" returns company ranking.
    #    b) cities — wins over the WEAK best_company patterns, so
    #       "where should I apply as a mobile dev?" returns wilaya data.
    #    c) WEAK best_company — fires only when no city pattern matched.
    #    d) skills, summary, fallback.
    if role:
        if _any_match(_BEST_COMPANY_STRONG, q):
            return {"intent": "best_company_for_role", "role": role}
        if _any_match(_CITIES_FOR_ROLE, q):
            return {"intent": "cities_for_role", "role": role}
        if _any_match(_BEST_COMPANY_WEAK, q):
            return {"intent": "best_company_for_role", "role": role}
        if _any_match(_SKILLS_FOR_ROLE, q):
            return {"intent": "skills_for_role", "role": role}
        if _any_match(_ROLE_SUMMARY, q):
            return {"intent": "role_summary", "role": role}
        return {"intent": "role_summary", "role": role}

    # 4) Market-wide skill ranking — no role, no skill
    if _any_match(_MOST_DEMANDED_SKILLS, q):
        return {"intent": "most_demanded_skills"}

    return None
