"""Shared API response envelopes and pagination schemas."""

from __future__ import annotations

from math import ceil
from typing import TypeVar

from pydantic import BaseModel

T = TypeVar("T")


class PaginationMeta(BaseModel):
    page: int
    page_size: int
    total: int
    total_pages: int


class ApiResponse[T](BaseModel):
    success: bool = True
    data: T
    message: str | None = None


class PaginatedResponse[T](BaseModel):
    success: bool = True
    data: list[T]
    pagination: PaginationMeta


def build_pagination(page: int, page_size: int, total: int) -> PaginationMeta:
    total_pages = max(1, ceil(total / page_size)) if page_size > 0 else 1
    return PaginationMeta(
        page=page,
        page_size=page_size,
        total=total,
        total_pages=total_pages,
    )
