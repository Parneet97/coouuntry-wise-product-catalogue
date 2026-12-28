"""No sign-in needed: reference data and the public catalogue."""
from fastapi import APIRouter, Query

from app.api.deps import DB
from app.schemas.common import CountryOut, Page
from app.schemas.public import LookupsOut, PublicProductOut
from app.services import public as svc

router = APIRouter(tags=["public"])


@router.get("/lookups", response_model=LookupsOut)
def lookups(db: DB):
    """Countries, the pack-size master list, and categories with subcategories."""
    return svc.lookups(db)


class PublicPage(Page[PublicProductOut]):
    country: CountryOut


@router.get("/public/products", response_model=PublicPage)
def public_products(db: DB, country: str = Query(..., min_length=2, max_length=2, description="Country code, e.g. GH"),
                    search: str | None = Query(None, max_length=100), category_id: int | None = None,
                    subcategory_id: int | None = None,
                    page: int = Query(1, ge=1), page_size: int = Query(12, ge=1, le=60)):
    c, items, total = svc.list_public(db, country_code=country, search=search, category_id=category_id,
                                      subcategory_id=subcategory_id, page=page, page_size=page_size)
    return {"country": c, "items": items, "total": total, "page": page, "page_size": page_size}
