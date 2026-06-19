"""
Generic envelope every API response is wrapped in.

Mirrors the TS interface:

    export interface ApiResponse<T> {
      data: T;
      meta?: {
        total?: number;
        page?: number;
        pageSize?: number;
      };
    }
"""
from __future__ import annotations

from typing import Generic, Optional, TypeVar

from pydantic import BaseModel, ConfigDict, Field

T = TypeVar("T")


class Meta(BaseModel):
    """Pagination / count metadata. Every field is optional so endpoints
    that do not paginate can omit the envelope's ``meta`` entirely."""

    model_config = ConfigDict(populate_by_name=True)

    total: Optional[int] = None
    page: Optional[int] = None
    page_size: Optional[int] = Field(default=None, alias="pageSize")


class ApiResponse(BaseModel, Generic[T]):
    """Generic envelope. Use as ``ApiResponse[List[Job]]``,
    ``ApiResponse[KpiSummary]``, etc."""

    model_config = ConfigDict(populate_by_name=True)

    data: T
    meta: Optional[Meta] = None
