"""Shared API schema building blocks."""

from __future__ import annotations

from math import ceil
from typing import Generic, TypeVar

from pydantic import BaseModel, ConfigDict, Field

ItemT = TypeVar("ItemT")

DEFAULT_PAGE_SIZE = 20
MAX_PAGE_SIZE = 100


class RequestSchema(BaseModel):
    """Base for request bodies: unknown fields are rejected with 422."""

    model_config = ConfigDict(extra="forbid")


class ResponseSchema(BaseModel):
    """Base for response bodies built from ORM objects."""

    model_config = ConfigDict(from_attributes=True)


class Page(BaseModel, Generic[ItemT]):
    """One page of a paginated collection."""

    items: list[ItemT]
    total: int = Field(ge=0, description="Total number of matching items.")
    page: int = Field(ge=1, description="1-based page number.")
    page_size: int = Field(ge=1, le=MAX_PAGE_SIZE)
    total_pages: int = Field(ge=0, description="Total number of pages (0 when empty).")

    @classmethod
    def build(cls, items: list[ItemT], *, total: int, page: int, page_size: int) -> "Page[ItemT]":
        return cls(
            items=items,
            total=total,
            page=page,
            page_size=page_size,
            total_pages=ceil(total / page_size) if total else 0,
        )
