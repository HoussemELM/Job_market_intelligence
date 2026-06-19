"""
Pydantic response models for the DZ.IT FastAPI backend.

These models are the Python-side mirror of `frontend/src/types/index.ts`.
The TypeScript file is the canonical contract; if a mismatch is ever
discovered between this package and the TS types, the fix goes here, not
on the frontend.

Field naming convention
-----------------------
- Python identifiers use ``snake_case`` (PEP 8 friendly).
- The JSON wire format uses ``camelCase`` to match the TypeScript types.
- Every model sets ``populate_by_name=True`` so both forms are accepted on
  ingest, and every router call serialises with ``by_alias=True`` so the
  wire format is always camelCase regardless of how it was constructed
  inside Python.
"""
from __future__ import annotations

from .enums import (
    ChatRole,
    ContractType,
    ExperienceLevel,
    InsightTone,
    JobCategory,
    SkillGroup,
    WorkMode,
)
from .envelope import ApiResponse, Meta
from .jobs import (
    CategoryStat,
    HeatmapCell,
    Job,
    KpiSummary,
)
from .analytics import (
    CityStat,
    CompanyStat,
    ExperienceSalaryPoint,
    SalaryRange,
    SkillStat,
    StoryInsight,
    StoryMetric,
    TrendPoint,
)
from .chat import (
    ChatMessageIn,
    ChatReference,
    ChatRequest,
    ChatResponse,
    QuickPrompt,
)

__all__ = [
    # Enums
    "ChatRole",
    "ContractType",
    "ExperienceLevel",
    "InsightTone",
    "JobCategory",
    "SkillGroup",
    "WorkMode",
    # Envelope
    "ApiResponse",
    "Meta",
    # Jobs
    "CategoryStat",
    "HeatmapCell",
    "Job",
    "KpiSummary",
    # Analytics
    "CityStat",
    "CompanyStat",
    "ExperienceSalaryPoint",
    "SalaryRange",
    "SkillStat",
    "StoryInsight",
    "StoryMetric",
    "TrendPoint",
    # Chat
    "ChatMessageIn",
    "ChatReference",
    "ChatRequest",
    "ChatResponse",
    "QuickPrompt",
]
