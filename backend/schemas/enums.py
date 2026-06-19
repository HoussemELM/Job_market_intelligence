"""
Closed enumerations — one per TypeScript literal-union in
``frontend/src/types/index.ts``.

Each enum subclasses ``str`` so JSON serialisation produces the bare
literal (``"onsite"`` not ``"WorkMode.ONSITE"``) and FastAPI's automatic
query-param parsing accepts the literal directly.
"""
from __future__ import annotations

from enum import Enum


class WorkMode(str, Enum):
    """TS: ``"onsite" | "remote" | "hybrid"``."""

    ONSITE = "onsite"
    REMOTE = "remote"
    HYBRID = "hybrid"


class ContractType(str, Enum):
    """TS: ``"CDI" | "CDD" | "Stage" | "Freelance" | "Alternance"``."""

    CDI = "CDI"
    CDD = "CDD"
    STAGE = "Stage"
    FREELANCE = "Freelance"
    ALTERNANCE = "Alternance"


class ExperienceLevel(str, Enum):
    """TS: ``"Junior" | "Mid" | "Senior" | "Lead"``."""

    JUNIOR = "Junior"
    MID = "Mid"
    SENIOR = "Senior"
    LEAD = "Lead"


class JobCategory(str, Enum):
    """TS: 10 high-level categories used everywhere."""

    SOFTWARE_ENGINEERING = "Software Engineering"
    DATA_AI = "Data & AI"
    DEVOPS_CLOUD = "DevOps & Cloud"
    CYBERSECURITY = "Cybersecurity"
    MOBILE_DEVELOPMENT = "Mobile Development"
    WEB_DEVELOPMENT = "Web Development"
    PRODUCT_DESIGN = "Product & Design"
    EMBEDDED_HARDWARE = "Embedded & Hardware"
    QA_TESTING = "QA & Testing"
    IT_SUPPORT = "IT Support"


class SkillGroup(str, Enum):
    """TS: ``SkillStat.group`` — 8 buckets for the skills page."""

    WEB = "Web"
    CLOUD = "Cloud"
    AI = "AI"
    MOBILE = "Mobile"
    DATA = "Data"
    SECURITY = "Security"
    TOOLS = "Tools"
    LANGUAGES = "Languages"


class InsightTone(str, Enum):
    """TS: ``StoryInsight.tone`` — colour tone for narrative cards."""

    POSITIVE = "positive"
    NEUTRAL = "neutral"
    WARNING = "warning"


class ChatRole(str, Enum):
    """TS: ``ChatMessage.role``."""

    USER = "user"
    ASSISTANT = "assistant"
    SYSTEM = "system"
