"""Reading the country layer: Available / Unavailable and pack sizes per country."""
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models import ChangeRequest, Country, Product, ProductCountry, RequestStatus
from app.services.common import like, paginate
from app.services.products import live_products


def country_states(db: Session, product_ids: list[int], country_ids: list[int]) -> dict:
    """(product_id, country_id) → ProductCountry. A missing pair = Unavailable."""
    if not product_ids or not country_ids:
        return {}
    rows = db.scalars(select(ProductCountry)
                      .where(ProductCountry.product_id.in_(product_ids), ProductCountry.country_id.in_(country_ids))
                      .options(selectinload(ProductCountry.pack_sizes)))
    return {(r.product_id, r.country_id): r for r in rows}


def pending_requests(db: Session, product_ids: list[int], country_ids: list[int]) -> dict:
    if not product_ids or not country_ids:
        return {}
    rows = db.scalars(select(ChangeRequest).where(ChangeRequest.product_id.in_(product_ids),
                                                  ChangeRequest.country_id.in_(country_ids),
                                                  ChangeRequest.status == RequestStatus.PENDING))
    return {(r.product_id, r.country_id): r for r in rows}


def list_availability(db: Session, *, country_id: int | None, search: str | None, category_id: int | None,
                      available: bool | None, page: int, page_size: int):
    """Every live product with its state in each country in scope.
    country_id None = all countries (Super Admin)."""
    countries = list(db.scalars(select(Country).order_by(Country.name)))
    if country_id is not None:
        countries = [c for c in countries if c.id == country_id]
    country_ids = [c.id for c in countries]

    stmt = live_products()
    if search and search.strip():
        stmt = stmt.where(Product.name.ilike(like(search)) | Product.sku.ilike(like(search)))
    if category_id:
        stmt = stmt.where(Product.category_id == category_id)
    if available is not None and country_id is not None:
        avail_ids = select(ProductCountry.product_id).where(ProductCountry.country_id == country_id,
                                                            ProductCountry.is_available.is_(True))
        stmt = stmt.where(Product.id.in_(avail_ids) if available else Product.id.not_in(avail_ids))
    products, total = paginate(db, stmt.order_by(Product.name, Product.id), page, page_size)

    ids = [p.id for p in products]
    states = country_states(db, ids, country_ids)
    pending = pending_requests(db, ids, country_ids)
    items = []
    for p in products:
        rows = []
        for c in countries:
            st = states.get((p.id, c.id))
            pr = pending.get((p.id, c.id))
            rows.append({"country_id": c.id, "code": c.code, "name": c.name,
                         "is_available": bool(st and st.is_available),
                         "pack_sizes": list(st.pack_sizes) if st else [],
                         "pending_request_id": pr.id if pr else None,
                         "pending_request_type": pr.type.value if pr else None})
        items.append((p, rows))
    return items, total
