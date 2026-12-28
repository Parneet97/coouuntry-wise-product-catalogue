from datetime import datetime

from pydantic import BaseModel, Field, field_validator, model_validator

from app.models.enums import RequestStatus, RequestType
from app.schemas.common import CountryOut, ORM, PackSizeOut, UserRef


class RequestIn(BaseModel):
    """Country Admin: one product per request. The country is never sent — it is
    the admin's own country, taken from their account."""
    product_id: int
    type: RequestType
    pack_size_ids: list[int] | None = None
    note: str | None = Field(default=None, max_length=500)

    @field_validator("note")
    @classmethod
    def blank_to_none(cls, v: str | None) -> str | None:
        return (v or "").strip() or None

    @model_validator(mode="after")
    def pack_sizes_match_type(self):
        if self.pack_size_ids is not None:
            self.pack_size_ids = sorted(set(self.pack_size_ids))
        if self.type == RequestType.CHANGE_PACK_SIZES and not self.pack_size_ids:
            raise ValueError("Choose at least one pack size")
        if self.type == RequestType.ACTIVATE and self.pack_size_ids == []:
            raise ValueError("Choose at least one pack size, or leave pack sizes out")
        if self.type == RequestType.DEACTIVATE and self.pack_size_ids:
            raise ValueError("A deactivation request has no pack sizes")
        return self


class ReviewIn(BaseModel):
    remark: str | None = Field(default=None, max_length=500)

    @field_validator("remark")
    @classmethod
    def blank_to_none(cls, v: str | None) -> str | None:
        return (v or "").strip() or None


class ProductRef(ORM):
    id: int
    name: str
    sku: str
    deleted: bool = False


class CountryState(BaseModel):
    is_available: bool
    pack_sizes: list[PackSizeOut]


class RequestEventOut(ORM):
    id: int
    action: str
    remark: str | None
    created_at: datetime
    actor: UserRef


class RequestOut(BaseModel):
    id: int
    product: ProductRef
    country: CountryOut
    type: RequestType
    status: RequestStatus
    pack_sizes: list[PackSizeOut]
    note: str | None
    review_remark: str | None
    requested_by: UserRef
    reviewed_by: UserRef | None
    created_at: datetime
    reviewed_at: datetime | None
    # pending: the country's approved state right now (to compare with the request)
    current: CountryState | None = None
    # approved: what the approval changed
    applied_changes: dict | None = None


class RequestDetailOut(RequestOut):
    events: list[RequestEventOut] = []
