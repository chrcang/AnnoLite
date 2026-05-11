from typing import Generic, TypeVar

from pydantic import BaseModel


DataT = TypeVar("DataT")


class ApiResponse(BaseModel, Generic[DataT]):
    code: int
    message: str
    data: DataT | None = None


class PageData(BaseModel, Generic[DataT]):
    items: list[DataT]
    page: int
    page_size: int
    total: int
    total_pages: int


class PagedResponse(ApiResponse[PageData[DataT]], Generic[DataT]):
    pass
