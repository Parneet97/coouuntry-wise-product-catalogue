"""Maker–checker requests.
POST /requests                 Country Admin submits (country = their own)
GET  /requests, /requests/{id} Super Admin: all; Country Admin: their country's
POST /requests/{id}/approve    Super Admin
POST /requests/{id}/reject     Super Admin (optional remark)"""
from fastapi import APIRouter, Query, status

from app.api.deps import DB, CountryAdmin, CurrentUser, SuperAdmin, scoped_country_id
from app.models import ChangeRequest, RequestStatus, RequestType
from app.schemas.common import Page
from app.schemas.request import RequestDetailOut, RequestIn, RequestOut, ReviewIn
from app.services import requests as svc

router = APIRouter(prefix="/requests", tags=["requests"])


def _out(db, req: ChangeRequest, detail: bool = False) -> dict:
    data = {
        "id": req.id, "country": req.country, "type": req.type, "status": req.status,
        "product": {"id": req.product.id, "name": req.product.name, "sku": req.product.sku,
                    "deleted": req.product.deleted_at is not None},
        "pack_sizes": req.pack_sizes, "note": req.note, "review_remark": req.review_remark,
        "requested_by": req.requested_by, "reviewed_by": req.reviewed_by,
        "created_at": req.created_at, "reviewed_at": req.reviewed_at, "applied_changes": req.applied_changes,
        "current": svc.current_state(db, req) if req.status == RequestStatus.PENDING else None,
    }
    if detail:
        data["events"] = req.events
    return data


@router.post("", response_model=RequestDetailOut, status_code=status.HTTP_201_CREATED)
def submit(body: RequestIn, db: DB, user: CountryAdmin):
    return _out(db, svc.submit(db, user, body), detail=True)


@router.get("", response_model=Page[RequestOut])
def list_requests(db: DB, user: CurrentUser, country_id: int | None = None,
                  status_: RequestStatus | None = Query(None, alias="status"),
                  type_: RequestType | None = Query(None, alias="type"),
                  search: str | None = Query(None, max_length=100),
                  page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100)):
    country_id = scoped_country_id(user, country_id)
    items, total = svc.list_requests(db, country_id=country_id, status=status_, type_=type_, search=search,
                                     page=page, page_size=page_size)
    return {"items": [_out(db, r) for r in items], "total": total, "page": page, "page_size": page_size}


@router.get("/{request_id}", response_model=RequestDetailOut)
def get_request(request_id: int, db: DB, user: CurrentUser):
    return _out(db, svc.get_request(db, request_id, user), detail=True)


@router.post("/{request_id}/approve", response_model=RequestDetailOut)
def approve(request_id: int, db: DB, user: SuperAdmin, body: ReviewIn | None = None):
    return _out(db, svc.approve(db, request_id, user, body.remark if body else None), detail=True)


@router.post("/{request_id}/reject", response_model=RequestDetailOut)
def reject(request_id: int, db: DB, user: SuperAdmin, body: ReviewIn | None = None):
    return _out(db, svc.reject(db, request_id, user, body.remark if body else None), detail=True)
