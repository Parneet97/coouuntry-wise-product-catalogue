"""Master products — Super Admin only."""
from fastapi import APIRouter, Query, Response, status

from app.api.deps import DB, SuperAdmin
from app.models import ProductStatus
from app.schemas.common import Page
from app.schemas.product import ProductIn, ProductOut
from app.services import products as svc

router = APIRouter(prefix="/products", tags=["products"])


@router.get("", response_model=Page[ProductOut])
def list_products(db: DB, _: SuperAdmin, search: str | None = Query(None, max_length=100),
                  category_id: int | None = None, status_: ProductStatus | None = Query(None, alias="status"),
                  page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100)):
    items, total = svc.list_products(db, search=search, category_id=category_id, status=status_,
                                     page=page, page_size=page_size)
    return {"items": items, "total": total, "page": page, "page_size": page_size}


@router.post("", response_model=ProductOut, status_code=status.HTTP_201_CREATED)
def create_product(body: ProductIn, db: DB, _: SuperAdmin):
    return svc.create_product(db, body)


@router.get("/{product_id}", response_model=ProductOut)
def get_product(product_id: int, db: DB, _: SuperAdmin):
    return svc.get_product(db, product_id)


@router.put("/{product_id}", response_model=ProductOut)
def update_product(product_id: int, body: ProductIn, db: DB, _: SuperAdmin):
    return svc.update_product(db, product_id, body)


@router.delete("/{product_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_product(product_id: int, db: DB, user: SuperAdmin):
    svc.delete_product(db, product_id, user)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
