"""
Response models served by ``routers/analytics.py``.

TypeScript interfaces mirrored here:
    SkillStat, CompanyStat, CityStat, TrendPoint, SalaryRange,
    ExperienceSalaryPoint, StoryInsight (+ nested StoryMetric)
"""
from __future__ import annotations

from typing import Optional

from pydantic import BaseModel, ConfigDict, Field

from .enums import ExperienceLevel, InsightTone, JobCategory, SkillGroup


# ─── Skills page ────────────────────────────────────────────────────────────


class SkillStat(BaseModel):
    """Row in ``GET /api/skills``. ``growth`` is the six-month-over-six-
    month percentage delta of how often the skill is requested."""

    model_config = ConfigDict(populate_by_name=True)

    skill: str
    count: int
    growth: float
    group: SkillGroup


# ─── Companies page ─────────────────────────────────────────────────────────


class CompanyStat(BaseModel):
    """Row in ``GET /api/companies`` — top hiring employers."""

    model_config = ConfigDict(populate_by_name=True)

    company: str
    openings: int
    top_category: JobCategory = Field(alias="topCategory")
    top_city: str = Field(alias="topCity")
    remote_share: float = Field(alias="remoteShare")
    sector: str


# ─── Locations page ─────────────────────────────────────────────────────────


class CityStat(BaseModel):
    """Row in ``GET /api/locations`` — per-wilaya hiring volume.

    The TS interface keeps the field name ``wilaya``; ``topCategory`` is
    the most-frequent category in that wilaya; ``growth`` is the recent-
    quarter percentage change.
    """

    model_config = ConfigDict(populate_by_name=True)

    wilaya: str
    count: int
    top_category: JobCategory = Field(alias="topCategory")
    growth: float


# ─── Trends page ────────────────────────────────────────────────────────────


class TrendPoint(BaseModel):
    """One month on the 18-month time series exposed by ``/api/trends``.

    ``month`` is the ISO ``YYYY-MM`` label, ``jobs`` is the total volume
    that month, ``remoteJobs`` the subset labelled remote, and
    ``uniqueCompanies`` the number of distinct employers active that
    month.
    """

    model_config = ConfigDict(populate_by_name=True)

    month: str
    jobs: int
    remote_jobs: int = Field(alias="remoteJobs")
    unique_companies: int = Field(alias="uniqueCompanies")


# ─── Salary aggregates (currently empty by design) ──────────────────────────


class SalaryRange(BaseModel):
    """Salary distribution for one role. Currently the aggregator emits
    an empty list because fewer than 5 % of Algerian IT advertisements
    publish a salary band; the model exists so the contract is honoured
    once a community salary panel is collected."""

    model_config = ConfigDict(populate_by_name=True)

    role: JobCategory
    min: float
    p25: float
    median: float
    p75: float
    max: float
    sample_size: int = Field(alias="sampleSize")


class ExperienceSalaryPoint(BaseModel):
    """Median salary per experience level. Same caveat as ``SalaryRange``
    above — empty in the current run."""

    model_config = ConfigDict(populate_by_name=True)

    experience: ExperienceLevel
    median: float
    p25: float
    p75: float


# ─── Storytelling page ──────────────────────────────────────────────────────


class StoryMetric(BaseModel):
    """Optional metric chip attached to a ``StoryInsight``."""

    model_config = ConfigDict(populate_by_name=True)

    label: str
    value: str


class StoryInsight(BaseModel):
    """Single narrative card on ``/storytelling`` and the home page."""

    model_config = ConfigDict(populate_by_name=True)

    id: str
    title: str
    body: str
    metric: Optional[StoryMetric] = None
    tone: Optional[InsightTone] = None
