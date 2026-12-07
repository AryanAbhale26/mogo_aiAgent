from typing import Generic, Literal, TypeVar

from pydantic import BaseModel

T = TypeVar("T")

Role = Literal["ADMIN", "EMPLOYEE"]


class Page(BaseModel, Generic[T]):
    items: list[T]
    total: int
    page: int
    page_size: int
