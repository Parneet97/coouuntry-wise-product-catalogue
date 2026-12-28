"""Country availability. Super Admin: every country. Country Admin: only their own."""
from fastapi import APIRouter, Query

from app.api.deps import DB, CurrentUser, scoped_country_id
from app.schemas.common import Page
from app.schemas.product import ProductOut, ProductWithAvailabilityOut
from app.services import availability as svc

router = APIRouter(prefix="/availability", tags=["availability"])


@router.get("", response_model=Page[ProductWithAvailabilityOut])
def list_availability(db: DB, user: CurrentUser, country_id: int | None = None,
                      search: str | None = Query(None, max_length=100), category_id: int | None = None,
                      available: bool | None = None,
                      page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100)):
    country_id = scoped_country_id(user, country_id)
    rows, total = svc.list_availability(db, country_id=country_id, search=search, category_id=category_id,
                                        available=available, page=page, page_size=page_size)
    items = [{**ProductOut.model_validate(p).model_dump(), "countries": countries} for p, countries in rows]
    return {"items": items, "total": total, "page": page, "page_size": page_size}
