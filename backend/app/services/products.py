"""Master product management (Super Admin)."""
from datetime import datetime, timezone

from sqlalchemy import delete, or_, select
from sqlalchemy.orm import Session, selectinload

from app.models import (Category, ChangeRequest, Country, CountryPackSize, PackSize, Product, ProductCountry,
                        ProductPackSize, ProductStatus, RequestEvent, RequestStatus, Subcategory, User)
from app.schemas.product import ProductIn
from app.services.common import Conflict, Invalid, NotFound, like, paginate


def live_products():
    """Products that are not deleted, with what their responses need loaded."""
    return (select(Product)
            .where(Product.deleted_at.is_(None))
            .options(selectinload(Product.category), selectinload(Product.subcategory),
                     selectinload(Product.pack_sizes)))


def list_products(db: Session, *, search: str | None, category_id: int | None, status: ProductStatus | None,
                  page: int, page_size: int) -> tuple[list[Product], int]:
    stmt = live_products()
    if search and search.strip():
        stmt = stmt.where(or_(Product.name.ilike(like(search)), Product.sku.ilike(like(search))))
    if category_id:
        stmt = stmt.where(Product.category_id == category_id)
    if status:
        stmt = stmt.where(Product.status == status)
    return paginate(db, stmt.order_by(Product.name, Product.id), page, page_size)


def get_product(db: Session, product_id: int) -> Product:
    product = db.scalar(live_products().where(Product.id == product_id))
    if product is None:
        raise NotFound("Product not found")
    return product


def _check_references(db: Session, data: ProductIn) -> None:
    if db.get(Category, data.category_id) is None:
        raise Invalid("Choose a valid category")
    if data.subcategory_id is not None:
        sub = db.get(Subcategory, data.subcategory_id)
        if sub is None or sub.category_id != data.category_id:
            raise Invalid("The subcategory does not belong to the chosen category")
    found = set(db.scalars(select(PackSize.id).where(PackSize.id.in_(data.pack_size_ids))))
    if found != set(data.pack_size_ids):
        raise Invalid("Pack sizes must be chosen from the master list")


def _check_sku_free(db: Session, sku: str, exclude_id: int | None = None) -> None:
    stmt = select(Product).where(Product.sku == sku, Product.deleted_at.is_(None))
    if exclude_id:
        stmt = stmt.where(Product.id != exclude_id)
    other = db.scalar(stmt)
    if other:
        raise Conflict(f"SKU {sku} is already used by “{other.name}”")


def create_product(db: Session, data: ProductIn) -> Product:
    _check_references(db, data)
    _check_sku_free(db, data.sku)
    product = Product(name=data.name, sku=data.sku, description=data.description, category_id=data.category_id,
                      subcategory_id=data.subcategory_id, status=data.status)
    db.add(product)
    db.flush()
    db.add_all(ProductPackSize(product_id=product.id, pack_size_id=p) for p in data.pack_size_ids)
    db.commit()
    return get_product(db, product.id)


def update_product(db: Session, product_id: int, data: ProductIn) -> Product:
    product = get_product(db, product_id)
    _check_references(db, data)
    _check_sku_free(db, data.sku, exclude_id=product.id)

    old_sizes = {p.id for p in product.pack_sizes}
    removed = old_sizes - set(data.pack_size_ids)
    if removed:
        _check_removal_leaves_sizes(db, product.id, removed)

    product.name, product.sku, product.description = data.name, data.sku, data.description
    product.category_id, product.subcategory_id, product.status = data.category_id, data.subcategory_id, data.status
    if removed:
        # also removes these sizes from every country (FK ON DELETE CASCADE)
        db.execute(delete(ProductPackSize).where(ProductPackSize.product_id == product.id,
                                                 ProductPackSize.pack_size_id.in_(removed)))
    db.add_all(ProductPackSize(product_id=product.id, pack_size_id=p) for p in set(data.pack_size_ids) - old_sizes)
    db.commit()
    db.expire_all()
    return get_product(db, product.id)


def _check_removal_leaves_sizes(db: Session, product_id: int, removed: set[int]) -> None:
    """Dropping a size from the master drops it from every country. Refuse if a
    country that sells the product would be left with no pack size at all."""
    rows = db.execute(
        select(ProductCountry.country_id, CountryPackSize.pack_size_id)
        .join(CountryPackSize, (CountryPackSize.product_id == ProductCountry.product_id)
              & (CountryPackSize.country_id == ProductCountry.country_id))
        .where(ProductCountry.product_id == product_id, ProductCountry.is_available.is_(True))).all()
    sizes_by_country: dict[int, set[int]] = {}
    for country_id, size_id in rows:
        sizes_by_country.setdefault(country_id, set()).add(size_id)
    stranded = [cid for cid, sizes in sizes_by_country.items() if sizes <= removed]
    if stranded:
        names = ", ".join(sorted(db.get(Country, c).name for c in stranded))
        raise Conflict(f"{names} sells this product only in the pack sizes you are removing, and would be left "
                       f"with none. Keep at least one of them, or have {names} change its pack sizes first.")


def delete_product(db: Session, product_id: int, actor: User) -> None:
    """Soft delete: the row stays for request history; it disappears from every
    list and the public page. Its pending requests are closed as rejected."""
    product = get_product(db, product_id)
    now = datetime.now(timezone.utc)
    product.deleted_at = now
    pending = db.scalars(select(ChangeRequest).where(ChangeRequest.product_id == product.id,
                                                     ChangeRequest.status == RequestStatus.PENDING)).all()
    remark = "Closed automatically: the product was deleted."
    for req in pending:
        req.status, req.reviewed_by_id, req.reviewed_at, req.review_remark = RequestStatus.REJECTED, actor.id, now, remark
        db.add(RequestEvent(request_id=req.id, action="rejected", actor_id=actor.id, remark=remark))
    db.commit()
