"""
Response models served by ``routers/jobs.py``.

TypeScript interfaces mirrored here:
    Job, KpiSummary, CategoryStat, HeatmapCell
"""
from __future__ import annotations

from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field

from .enums import ContractType, ExperienceLevel, JobCategory, WorkMode


# ─── Core record ────────────────────────────────────────────────────────────


class Job(BaseModel):
    """Single job posting, projected to the front-end schema.

    TS::

        export interface Job {
          id: string;
          title: string;
          category: JobCategory;
          company: string;
          wilaya: string;
          workMode: WorkMode;
          contract: ContractType;
          experience: ExperienceLevel;
          experienceYears: number | null;
          skills: string[];
          description: string;
          source: string;
          url: string | null;
          postedDate: string;
          salaryMin?: number | null;
          salaryMax?: number | null;
        }
    """

    model_config = ConfigDict(populate_by_name=True)

    id: str
    title: str
    category: JobCategory
    company: str
    wilaya: str
    work_mode: WorkMode = Field(alias="workMode")
    contract: ContractType
    experience: ExperienceLevel
    experience_years: Optional[float] = Field(default=None, alias="experienceYears")
    skills: List[str] = Field(default_factory=list)
    description: str = ""
    source: str
    url: Optional[str] = None
    posted_date: str = Field(alias="postedDate")
    salary_min: Optional[float] = Field(default=None, alias="salaryMin")
    salary_max: Optional[float] = Field(default=None, alias="salaryMax")


# ─── KPI summary (front-page hero cards) ────────────────────────────────────


class KpiSummary(BaseModel):
    """One object, ten headline numbers + two optional salary KPIs.

    Mirrors ``KpiSummary`` in ``types/index.ts``. ``avgSalary`` and
    ``medianSalary`` are intentionally nullable: under five per cent of
    Algerian IT advertisements publish a salary band, so the aggregator
    emits ``null`` rather than fabricating a distribution.
    """

    model_config = ConfigDict(populate_by_name=True)

    total_jobs: int = Field(alias="totalJobs")
    total_companies: int = Field(alias="totalCompanies")
    total_wilayas: int = Field(alias="totalWilayas")
    top_skill: str = Field(alias="topSkill")
    top_city: str = Field(alias="topCity")
    top_category: str = Field(alias="topCategory")
    remote_pct: float = Field(alias="remotePct")
    avg_skills_per_job: float = Field(alias="avgSkillsPerJob")
    jobs_last_30_days: int = Field(alias="jobsLast30Days")
    growth_rate: float = Field(alias="growthRate")
    avg_salary: Optional[float] = Field(default=None, alias="avgSalary")
    median_salary: Optional[float] = Field(default=None, alias="medianSalary")


# ─── Category mix ───────────────────────────────────────────────────────────


class CategoryStat(BaseModel):
    """Row in ``GET /api/jobs/categories``."""

    model_config = ConfigDict(populate_by_name=True)

    category: JobCategory
    count: int
    share: float


# ─── Heatmap cell ───────────────────────────────────────────────────────────


class HeatmapCell(BaseModel):
    """Single cell in the category × wilaya heat-map.

    Note the TS field name is ``city`` even though the value is a wilaya
    (Algerian administrative region). We preserve the TS naming so the
    frontend chart code is untouched.
    """

    model_config = ConfigDict(populate_by_name=True)

    city: str
    category: JobCategory
    count: int
