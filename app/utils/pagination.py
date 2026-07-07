from typing import Generic, TypeVar, Sequence
from pydantic import BaseModel, computed_field
from fastapi import Query

T = TypeVar("T")


class PageParams:
    """Reusable pagination parameters as a FastAPI dependency."""
    def __init__(
        self,
        skip: int = Query(default=0, ge=0, description="Number of records to skip"),
        limit: int = Query(default=20, ge=1, le=100, description="Max records to return"),
    ) -> None:
        self.skip = skip
        self.limit = limit

    @property
    def offset(self) -> int:
        """Alias for skip — supports both params.skip and params.offset."""
        return self.skip


async def pagination_params(
    skip: int = Query(default=0, ge=0, description="Number of records to skip"),
    limit: int = Query(default=20, ge=1, le=100, description="Max records to return"),
) -> PageParams:
    return PageParams(skip=skip, limit=limit)


class PaginatedResponse(BaseModel, Generic[T]):
    items: Sequence[T]
    total: int
    skip: int
    limit: int

    @computed_field
    @property
    def has_more(self) -> bool:
        return (self.skip + self.limit) < self.total

    @computed_field
    @property
    def page(self) -> int:
        return (self.skip // self.limit) + 1 if self.limit > 0 else 1

    @computed_field
    @property
    def total_pages(self) -> int:
        return max(1, -(-self.total // self.limit)) if self.limit > 0 else 1

    @classmethod
    def build(
        cls,
        items: Sequence,
        total: int,
        params: PageParams,
    ) -> "PaginatedResponse":
        """
        Factory method — builds a PaginatedResponse from items + total + PageParams.
        Usage: PaginatedResponse.build(items, total, params)
        """
        return cls(
            items=items,
            total=total,
            skip=params.skip,
            limit=params.limit,
        )

    model_config = {"from_attributes": True}