import re
from datetime import datetime

from pydantic import BaseModel, Field, field_validator

from app.models.enums import ProductStatus
from app.schemas.common import NamedRef, ORM, PackSizeOut

SKU_RE = re.compile(r"^[A-Z0-9][A-Z0-9-]{1,38}[A-Z0-9]$")


class ProductIn(BaseModel):
    """Create and full update (PUT) use the same body."""
    name: str = Field(min_length=2, max_length=150)
    sku: str = Field(max_length=60)   # length + format are checked by sku_format (one clear message)
    description: str = Field(default="", max_length=2000)
    category_id: int
    subcategory_id: int | None = None
    pack_size_ids: list[int] = Field(min_length=1, description="At least one pack size from the master list")
    status: ProductStatus = ProductStatus.ACTIVE

    @field_validator("name", "description")
    @classmethod
    def strip(cls, v: str) -> str:
        return v.strip()

    @field_validator("sku")
    @classmethod
    def sku_format(cls, v: str) -> str:
        v = v.strip().upper()
        if not SKU_RE.match(v):
            raise ValueError("SKU: 3–40 characters, letters, digits and hyphens only (e.g. RICE-BAS-001)")
        return v

    @field_validator("pack_size_ids")
    @classmethod
    def unique_ids(cls, v: list[int]) -> list[int]:
        return sorted(set(v))


class CountryAvailabilityOut(BaseModel):
    country_id: int
    code: str
    name: str
    is_available: bool
    pack_sizes: list[PackSizeOut]
    pending_request_id: int | None = None
    pending_request_type: str | None = None


class ProductOut(ORM):
    id: int
    name: str
    sku: str
    description: str
    category: NamedRef
    subcategory: NamedRef | None
    status: ProductStatus
    pack_sizes: list[PackSizeOut]
    created_at: datetime
    updated_at: datetime


class ProductWithAvailabilityOut(ProductOut):
    countries: list[CountryAvailabilityOut] = []
