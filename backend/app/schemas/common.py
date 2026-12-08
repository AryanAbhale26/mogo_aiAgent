from typing import Generic, Literal, TypeVar

from pydantic import BaseModel

T = TypeVar("T")

# SUPERADMIN: Mogo's own operator; manages companies, belongs to none, sees no company data.
# ADMIN: a company's admin. EMPLOYEE: a company's staff (chat only).
Role = Literal["SUPERADMIN", "ADMIN", "EMPLOYEE"]
CompanyRole = Literal["ADMIN", "EMPLOYEE"]  # the roles a company admin can give


class Page(BaseModel, Generic[T]):
    items: list[T]
    total: int
    page: int
    page_size: int
