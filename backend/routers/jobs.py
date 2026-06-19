"""Jobs router - analytics aggregates + filtered job listing."""
from __future__ import annotations

from typing import List, Optional

from fastapi import APIRouter, HTTPException, Query

from schemas import (
    ApiResponse,
    CategoryStat,
    HeatmapCell,
    Job,
    KpiSummary,
    Meta,
)
from services import data_service as ds

router = APIRouter()


@router.get(
    "/summary",
    response_model=ApiResponse[KpiSummary],
    response_model_by_alias=True,
    summary="Hero KPI cards for the dashboard's overview page.",
)
def get_summary() -> ApiResponse[KpiSummary]:
    payload = ds.kpi_summary() or {}
    try:
        kpi = KpiSummary.model_validate(payload)
    except Exception as exc:
        # TODO: aggregator bug - kpi_summary.json drifted from the TS contract.
        raise HTTPException(
            status_code=500,
            detail=f"kpi_summary.json failed schema validation: {exc}",
        ) from exc
    return ApiResponse[KpiSummary](data=kpi)


@router.get(
    "/categories",
    response_model=ApiResponse[List[CategoryStat]],
    response_model_by_alias=True,
    summary="Counts and shares per high-level IT category.",
)
def get_categories() -> ApiResponse[List[CategoryStat]]:
    rows = ds.categories() or []
    items = [CategoryStat.model_validate(r) for r in rows]
    return ApiResponse[List[CategoryStat]](data=items, meta=Meta(total=len(items)))


@router.get(
    "/heatmap",
    response_model=ApiResponse[List[HeatmapCell]],
    response_model_by_alias=True,
    summary="Category x wilaya demand-intensity matrix.",
)
def get_heatmap() -> ApiResponse[List[HeatmapCell]]:
    rows = ds.heatmap() or []
    items = [HeatmapCell.model_validate(r) for r in rows]
    return ApiResponse[List[HeatmapCell]](data=items, meta=Meta(total=len(items)))


@router.get(
    "",
    response_model=ApiResponse[List[Job]],
    response_model_by_alias=True,
    summary="Paginated, filterable list of jobs from the enriched corpus.",
)
def list_jobs(
    search: Optional[str] = Query(None),
    categories: Optional[str] = Query(None),
    workModes: Optional[str] = Query(None),
    contracts: Optional[str] = Query(None),
    experience: Optional[str] = Query(None),
    skills: Optional[str] = Query(None),
    cities: Optional[str] = Query(None),
    companies: Optional[str] = Query(None),
    dateFrom: Optional[str] = Query(None),
    dateTo: Optional[str] = Query(None),
    page: int = Query(default=1, ge=1),
    pageSize: int = Query(default=20, ge=1, le=100),
) -> ApiResponse[List[Job]]:
    corpus = ds.get_enriched_jobs()
    filtered = ds.filter_jobs(
        corpus,
        search=search,
        categories=ds._split_csv(categories),
        work_modes=ds._split_csv(workModes),
        contracts=ds._split_csv(contracts),
        experience=ds._split_csv(experience),
        skills=ds._split_csv(skills),
        cities=ds._split_csv(cities),
        companies=ds._split_csv(companies),
        date_from=ds._parse_iso_date(dateFrom),
        date_to=ds._parse_iso_date(dateTo),
    )
    offset = (page - 1) * pageSize
    items = filtered[offset : offset + pageSize]
    return ApiResponse[List[Job]](
        data=items,
        meta=Meta(total=len(filtered), page=page, page_size=pageSize),
    )
