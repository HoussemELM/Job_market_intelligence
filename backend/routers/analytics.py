"""Analytics router - one endpoint per dashboard aggregate."""
from __future__ import annotations

from typing import List

from fastapi import APIRouter

from schemas import (
    ApiResponse,
    CityStat,
    CompanyStat,
    ExperienceSalaryPoint,
    Meta,
    SalaryRange,
    SkillStat,
    StoryInsight,
    TrendPoint,
)
from services import data_service as ds

router = APIRouter()


@router.get(
    "/skills",
    response_model=ApiResponse[List[SkillStat]],
    response_model_by_alias=True,
    summary="Top skills with six-month-over-six-month growth rate.",
)
def skills() -> ApiResponse[List[SkillStat]]:
    rows = ds.skills() or []
    items = [SkillStat.model_validate(r) for r in rows]
    return ApiResponse[List[SkillStat]](data=items, meta=Meta(total=len(items)))


@router.get(
    "/companies",
    response_model=ApiResponse[List[CompanyStat]],
    response_model_by_alias=True,
    summary="Leader board of employers by posting count.",
)
def companies() -> ApiResponse[List[CompanyStat]]:
    rows = ds.companies() or []
    items = [CompanyStat.model_validate(r) for r in rows]
    return ApiResponse[List[CompanyStat]](data=items, meta=Meta(total=len(items)))


@router.get(
    "/locations",
    response_model=ApiResponse[List[CityStat]],
    response_model_by_alias=True,
    summary="Per-wilaya hiring volume with recent-quarter growth.",
)
def locations() -> ApiResponse[List[CityStat]]:
    rows = ds.locations() or []
    items = [CityStat.model_validate(r) for r in rows]
    return ApiResponse[List[CityStat]](data=items, meta=Meta(total=len(items)))


@router.get(
    "/trends",
    response_model=ApiResponse[List[TrendPoint]],
    response_model_by_alias=True,
    summary="Monthly job-posting volume, remote share and active employers.",
)
def trends() -> ApiResponse[List[TrendPoint]]:
    rows = ds.trends() or []
    items = [TrendPoint.model_validate(r) for r in rows]
    return ApiResponse[List[TrendPoint]](data=items, meta=Meta(total=len(items)))


@router.get(
    "/salaries",
    response_model=ApiResponse[List[SalaryRange]],
    response_model_by_alias=True,
    summary="Salary distribution per role (empty - no public data).",
)
def salaries() -> ApiResponse[List[SalaryRange]]:
    rows = ds.salaries() or []
    items = [SalaryRange.model_validate(r) for r in rows]
    return ApiResponse[List[SalaryRange]](data=items, meta=Meta(total=len(items)))


@router.get(
    "/salaries/experience",
    response_model=ApiResponse[List[ExperienceSalaryPoint]],
    response_model_by_alias=True,
    summary="Salary by experience level (empty - no public data).",
)
def salaries_experience() -> ApiResponse[List[ExperienceSalaryPoint]]:
    rows = ds.experience_salaries() or []
    items = [ExperienceSalaryPoint.model_validate(r) for r in rows]
    return ApiResponse[List[ExperienceSalaryPoint]](data=items, meta=Meta(total=len(items)))


@router.get(
    "/insights",
    response_model=ApiResponse[List[StoryInsight]],
    response_model_by_alias=True,
    summary="Curated narrative cards for the storytelling page.",
)
def insights() -> ApiResponse[List[StoryInsight]]:
    rows = ds.insights() or []
    items = [StoryInsight.model_validate(r) for r in rows]
    return ApiResponse[List[StoryInsight]](data=items, meta=Meta(total=len(items)))
