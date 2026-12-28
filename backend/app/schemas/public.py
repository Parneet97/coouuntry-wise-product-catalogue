from pydantic import BaseModel

from app.schemas.common import CountryOut, NamedRef, ORM, PackSizeOut


class SubcategoryOut(ORM):
    id: int
    name: str


class CategoryOut(ORM):
    id: int
    name: str
    subcategories: list[SubcategoryOut]


class LookupsOut(BaseModel):
    countries: list[CountryOut]
    pack_sizes: list[PackSizeOut]
    categories: list[CategoryOut]


class PublicProductOut(BaseModel):
    id: int
    name: str
    sku: str
    description: str
    category: NamedRef
    subcategory: NamedRef | None
    pack_sizes: list[PackSizeOut]   # the selected country's pack sizes
