"""
Skill-filter pre-pass for the RAG retriever.

When a user query mentions a known technical skill (Python, React, Docker,
AWS, ...), the retriever can be dramatically more accurate if it restricts
the candidate pool to chunks that actually mention the skill BEFORE
computing cosine similarity. Pure dense retrieval treats "Python" and
"Pandas" as similar and may rank a Pandas job above a Python job for a
"Python jobs" query; lexical pre-filtering fixes that without changing
the embedding model.

The canonical skill list is seeded from
``notebooks/lib/dashboard_aggregates.py::SKILL_GROUPS`` so the eight
skill groups the dashboard uses (Web, Cloud, AI, Mobile, Data, Security,
Languages, Tools) stay consistent.
"""
from __future__ import annotations

import re
from typing import Iterable


# ─── Canonical skill list ───────────────────────────────────────────────────
#
# Mirrors the SKILL_GROUPS dict in dashboard_aggregates.py plus a few
# aliases the LLM enrichment commonly emits (e.g. "Sklearn" vs
# "scikit-learn"). Keep entries lowercase; matching is case-insensitive.
CANONICAL_SKILLS: dict[str, list[str]] = {
    # name -> aliases that should also count as a mention
    "python":      ["python", "python3", "py3"],
    "javascript":  ["javascript", "js"],
    "typescript":  ["typescript", "ts"],
    "java":        ["java"],
    "c#":          ["c#", ".net", "dotnet", "csharp"],
    "php":         ["php"],
    "go":          ["golang", "go"],
    "rust":        ["rust"],
    "c++":         ["c++", "cpp"],

    "react":       ["react", "reactjs", "react.js"],
    "angular":     ["angular", "angularjs"],
    "vue":         ["vuejs", "vue.js", "vue"],
    "nextjs":      ["nextjs", "next.js"],
    "node":        ["node.js", "nodejs", "node"],
    "laravel":     ["laravel"],
    "django":      ["django"],
    "spring boot": ["spring boot", "springboot"],
    "express":     ["express", "expressjs"],
    "html":        ["html", "html5"],
    "css":         ["css", "css3"],
    "tailwind":    ["tailwind", "tailwindcss"],
    "graphql":     ["graphql"],

    "docker":      ["docker"],
    "kubernetes":  ["kubernetes", "k8s"],
    "aws":         ["aws", "amazon web services"],
    "azure":       ["azure"],
    "gcp":         ["gcp", "google cloud"],
    "terraform":   ["terraform"],
    "ansible":     ["ansible"],

    "tensorflow":  ["tensorflow", "tf"],
    "pytorch":     ["pytorch", "torch"],
    "scikit-learn":["scikit-learn", "sklearn"],
    "pandas":      ["pandas"],
    "numpy":       ["numpy"],
    "huggingface": ["huggingface", "hugging face"],
    "transformers":["transformers"],
    "langchain":   ["langchain"],

    "sql":         ["sql"],
    "postgresql":  ["postgresql", "postgres"],
    "mysql":       ["mysql"],
    "mongodb":     ["mongodb", "mongo"],
    "redis":       ["redis"],
    "tableau":     ["tableau"],
    "power bi":    ["power bi", "powerbi"],
    "spark":       ["spark", "apache spark"],
    "hadoop":      ["hadoop"],

    "flutter":     ["flutter"],
    "swift":       ["swift"],
    "kotlin":      ["kotlin"],
    "react native":["react native"],
    "ionic":       ["ionic"],

    "siem":        ["siem"],
    "owasp":       ["owasp"],
    "kali":        ["kali", "kali linux"],
    "penetration testing": ["pentest", "penetration testing", "pen-test"],
    "cisco":       ["cisco"],

    "git":         ["git"],
    "jira":        ["jira"],
    "figma":       ["figma"],
    "linux":       ["linux"],
}


# Pre-compile a single regex for fast lookup. Each canonical skill maps to
# all of its alias spellings, joined as an alternation with word boundaries.
def _build_pattern() -> re.Pattern[str]:
    parts = []
    for canonical, aliases in CANONICAL_SKILLS.items():
        for a in aliases:
            # Escape regex specials in the alias; allow inner spaces to
            # match optional whitespace.
            escaped = re.escape(a).replace(r"\ ", r"\s+")
            parts.append(f"(?P<_{len(parts)}>{escaped})")
    pattern = "|".join(parts)
    return re.compile(rf"(?<!\w)(?:{pattern})(?!\w)", re.IGNORECASE)


_SKILL_RE = _build_pattern()
# Reverse lookup: aliasi (position in `parts`) -> canonical name. Used to
# resolve a regex match back to its canonical skill.
_GROUP_TO_CANONICAL: list[str] = [
    canonical
    for canonical, aliases in CANONICAL_SKILLS.items()
    for _ in aliases
]


def extract_skills(text: str) -> set[str]:
    """Return the set of canonical skill names mentioned in `text`.

    Empty when the text mentions no known skill — caller treats that as
    "no pre-filter, run normal dense retrieval over the full pool".
    """
    if not text:
        return set()
    found: set[str] = set()
    for m in _SKILL_RE.finditer(text):
        # Find which named group matched.
        for name, val in m.groupdict().items():
            if val is not None and name.startswith("_"):
                idx = int(name[1:])
                found.add(_GROUP_TO_CANONICAL[idx])
                break
    return found


def chunk_mentions_any(chunk: dict, skills: Iterable[str]) -> bool:
    """True if a chunk's stored skills list or text body mentions any of
    the requested canonical skills.

    Robust to the two ways the index_builder stores skills:
      - Header line `Skills: React, Docker, ...` inside chunk['text']
      - The full text body of the description.
    """
    if not skills:
        return True
    text = (chunk.get("text") or "").lower()
    wanted = {s.lower() for s in skills}
    # Quick path: any alias substring match in the chunk text.
    for s in wanted:
        # Use the same word-boundary discipline as the query matcher so we
        # don't over-match (e.g. "go" shouldn't match "google").
        if re.search(rf"(?<!\w){re.escape(s)}(?!\w)", text):
            return True
    return False


def filter_candidates(
    chunks: list[dict],
    query: str,
    *,
    min_pool: int = 30,
) -> tuple[list[dict], set[str]]:
    """Return (candidate_chunks, detected_skills).

    - If the query mentions no known skill, returns the full pool unchanged.
    - If skills ARE mentioned, returns only chunks that mention any of
      them, with one safety valve: if the filtered pool would be smaller
      than ``min_pool`` we fall back to the full pool, since over-
      restricting kills retrieval quality on rare skills.
    """
    skills = extract_skills(query)
    if not skills:
        return chunks, set()
    filtered = [c for c in chunks if chunk_mentions_any(c, skills)]
    if len(filtered) < min_pool:
        return chunks, skills  # too few matches; don't restrict
    return filtered, skills
