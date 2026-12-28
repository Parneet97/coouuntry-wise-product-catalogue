"""The public catalogue: what a visitor sees for one country."""
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models import Category, Country, PackSize, Product, ProductCountry, ProductStatus
from app.services.availability import country_states
from app.services.common import NotFound, like, paginate


def lookups(db: Session) -> dict:
    return {"countries": list(db.scalars(select(Country).order_by(Country.name))),
            "pack_sizes": list(db.scalars(select(PackSize).order_by(PackSize.grams))),
            "categories": list(db.scalars(select(Category).order_by(Category.name)
                                          .options(selectinload(Category.subcategories))))}


def list_public(db: Session, *, country_code: str, search: str | None, category_id: int | None,
                subcategory_id: int | None, page: int, page_size: int):
    country = db.scalar(select(Country).where(Country.code == country_code.upper()))
    if country is None:
        raise NotFound("Unknown country")
    # Active master product AND approved Available in this country
    stmt = (select(Product)
            .join(ProductCountry, (ProductCountry.product_id == Product.id) & (ProductCountry.country_id == country.id))
            .where(Product.deleted_at.is_(None), Product.status == ProductStatus.ACTIVE,
                   ProductCountry.is_available.is_(True))
            .options(selectinload(Product.category), selectinload(Product.subcategory)))
    if search and search.strip():
        stmt = stmt.where(Product.name.ilike(like(search)))
    if category_id:
        stmt = stmt.where(Product.category_id == category_id)
    if subcategory_id:
        stmt = stmt.where(Product.subcategory_id == subcategory_id)
    products, total = paginate(db, stmt.order_by(Product.name, Product.id), page, page_size)
    states = country_states(db, [p.id for p in products], [country.id])
    items = [{"id": p.id, "name": p.name, "sku": p.sku, "description": p.description,
              "category": p.category, "subcategory": p.subcategory,
              "pack_sizes": list(states[(p.id, country.id)].pack_sizes)} for p in products]
    return country, items, total
