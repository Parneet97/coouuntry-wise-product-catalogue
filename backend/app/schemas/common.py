from typing import Generic, TypeVar

from pydantic import BaseModel, ConfigDict

T = TypeVar("T")


class ORM(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class Page(BaseModel, Generic[T]):
    items: list[T]
    total: int
    page: int
    page_size: int


class CountryOut(ORM):
    id: int
    code: str
    name: str


class PackSizeOut(ORM):
    id: int
    label: str
    grams: int


class NamedRef(ORM):
    id: int
    name: str


class UserRef(ORM):
    id: int
    full_name: str
    email: str
