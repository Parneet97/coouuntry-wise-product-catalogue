"""Maker–checker workflow.

  Country Admin (maker)  submits ONE request for ONE product in THEIR country:
                         activate / deactivate / change_pack_sizes
  Super Admin (checker)  approves or rejects it.

Rules:
  • Only approve() writes to the country catalogue (product_countries /
    country_pack_sizes). submit() and reject() never touch it, so a pending
    or rejected request cannot change what is live.
  • One pending request per product per country (also a unique index).
  • A request is decided once: approve/reject lock the row (SELECT … FOR UPDATE)
    and refuse anything that is no longer pending, so two reviewers clicking
    at the same moment cannot both apply it.
  • approve() re-checks the request against the data as it is NOW (the product
    may have been deleted, or its master pack sizes changed, since submission).
"""
from datetime import datetime, timezone

from sqlalchemy import delete, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.models import (ChangeRequest, ChangeRequestPackSize, CountryPackSize, PackSize, Product,
                        ProductCountry, RequestEvent, RequestStatus, RequestType, Role, User)
from app.schemas.request import RequestIn
from app.services.common import Conflict, Invalid, NotFound, like, paginate

LABEL = {RequestType.ACTIVATE: "activation", RequestType.DEACTIVATE: "deactivation",
         RequestType.CHANGE_PACK_SIZES: "pack-size change"}


# ── state helpers ───────────────────────────────────────────────────────────

def _state(db: Session, product_id: int, country_id: int) -> tuple[bool, list[PackSize]]:
    """The approved state of a product in a country: (available?, pack sizes)."""
    row = db.scalar(select(ProductCountry).where(ProductCountry.product_id == product_id,
                                                 ProductCountry.country_id == country_id)
                    .options(selectinload(ProductCountry.pack_sizes)))
    return (bool(row and row.is_available), list(row.pack_sizes) if row else [])


def _snapshot(available: bool, sizes: list[PackSize]) -> dict:
    return {"is_available": available, "pack_sizes": [s.label for s in sizes]}


def _check_sizes_in_master(product: Product, size_ids: list[int]) -> None:
    master = {s.id for s in product.pack_sizes}
    missing = [i for i in size_ids if i not in master]
    if missing:
        allowed = ", ".join(s.label for s in product.pack_sizes) or "none"
        raise Invalid(f"Choose pack sizes this product is made in ({allowed})")


# ── maker ───────────────────────────────────────────────────────────────────

def submit(db: Session, user: User, data: RequestIn) -> ChangeRequest:
    country_id = user.country_id           # never from the request body
    product = db.scalar(select(Product).where(Product.id == data.product_id, Product.deleted_at.is_(None))
                        .options(selectinload(Product.pack_sizes)))
    if product is None:
        raise NotFound("Product not found")

    pending = db.scalar(select(ChangeRequest).where(ChangeRequest.product_id == product.id,
                                                    ChangeRequest.country_id == country_id,
                                                    ChangeRequest.status == RequestStatus.PENDING))
    if pending:
        raise Conflict(f"Request #{pending.id} for this product is still pending. "
                       "Wait for it to be reviewed before sending another.")

    available, sizes = _state(db, product.id, country_id)
    current_ids = sorted(s.id for s in sizes)
    if data.pack_size_ids:
        _check_sizes_in_master(product, data.pack_size_ids)
    if data.type == RequestType.ACTIVATE and available:
        raise Conflict("This product is already available in your country")
    if data.type == RequestType.DEACTIVATE and not available:
        raise Conflict("This product is already unavailable in your country")
    if data.type == RequestType.CHANGE_PACK_SIZES and data.pack_size_ids == current_ids:
        raise Conflict("These are already the pack sizes for your country")

    req = ChangeRequest(product_id=product.id, country_id=country_id, type=data.type, note=data.note,
                        requested_by_id=user.id, status=RequestStatus.PENDING)
    db.add(req)
    try:
        db.flush()
    except IntegrityError:               # a second submit raced past the check above
        db.rollback()
        raise Conflict("A request for this product is already pending")
    db.add_all(ChangeRequestPackSize(request_id=req.id, pack_size_id=i) for i in (data.pack_size_ids or []))
    db.add(RequestEvent(request_id=req.id, action="submitted", actor_id=user.id, remark=data.note))
    db.commit()
    return get_request(db, req.id, user)


# ── reading ─────────────────────────────────────────────────────────────────

def _with_relations(stmt):
    return stmt.options(selectinload(ChangeRequest.product), selectinload(ChangeRequest.country),
                        selectinload(ChangeRequest.requested_by), selectinload(ChangeRequest.reviewed_by),
                        selectinload(ChangeRequest.pack_sizes))


def list_requests(db: Session, *, country_id: int | None, status: RequestStatus | None,
                  type_: RequestType | None, search: str | None, page: int, page_size: int):
    stmt = _with_relations(select(ChangeRequest))
    if country_id is not None:
        stmt = stmt.where(ChangeRequest.country_id == country_id)
    if status:
        stmt = stmt.where(ChangeRequest.status == status)
    if type_:
        stmt = stmt.where(ChangeRequest.type == type_)
    if search and search.strip():
        stmt = stmt.join(Product).where(Product.name.ilike(like(search)) | Product.sku.ilike(like(search)))
    return paginate(db, stmt.order_by(ChangeRequest.created_at.desc(), ChangeRequest.id.desc()), page, page_size)


def get_request(db: Session, request_id: int, user: User) -> ChangeRequest:
    req = db.scalar(_with_relations(select(ChangeRequest).where(ChangeRequest.id == request_id))
                    .options(selectinload(ChangeRequest.events).selectinload(RequestEvent.actor)))
    # another country's request is "not found" for a Country Admin (no leaking that it exists)
    if req is None or (user.role == Role.COUNTRY_ADMIN and req.country_id != user.country_id):
        raise NotFound("Request not found")
    return req


def current_state(db: Session, req: ChangeRequest) -> dict:
    available, sizes = _state(db, req.product_id, req.country_id)
    return {"is_available": available, "pack_sizes": sizes}


# ── checker ─────────────────────────────────────────────────────────────────

def _lock_pending(db: Session, request_id: int) -> ChangeRequest:
    req = db.scalar(select(ChangeRequest).where(ChangeRequest.id == request_id).with_for_update())
    if req is None:
        raise NotFound("Request not found")
    if req.status != RequestStatus.PENDING:
        raise Conflict(f"This request was already {req.status.value}")
    return req


def _decide(db: Session, req: ChangeRequest, reviewer: User, status: RequestStatus, remark: str | None) -> None:
    req.status, req.reviewed_by_id, req.reviewed_at = status, reviewer.id, datetime.now(timezone.utc)
    req.review_remark = remark
    db.add(RequestEvent(request_id=req.id, action=status.value, actor_id=reviewer.id, remark=remark))


def approve(db: Session, request_id: int, reviewer: User, remark: str | None) -> ChangeRequest:
    req = _lock_pending(db, request_id)
    product = db.scalar(select(Product).where(Product.id == req.product_id)
                        .options(selectinload(Product.pack_sizes)))
    if product.deleted_at is not None:
        raise Conflict("The product has been deleted. Reject this request instead.")
    requested = [s.id for s in db.scalars(select(PackSize).join(ChangeRequestPackSize)
                                          .where(ChangeRequestPackSize.request_id == req.id))]
    if requested:
        try:
            _check_sizes_in_master(product, requested)
        except Invalid:
            raise Conflict("The product's master pack sizes changed after this request was sent, so it no "
                           "longer fits. Reject it and ask for a new request.")

    # lock (or create) the country row this approval changes
    db.execute(insert(ProductCountry).values(product_id=req.product_id, country_id=req.country_id,
                                             is_available=False).on_conflict_do_nothing())
    row = db.scalar(select(ProductCountry).where(ProductCountry.product_id == req.product_id,
                                                 ProductCountry.country_id == req.country_id).with_for_update())
    before_available, before_sizes = _state(db, req.product_id, req.country_id)

    if req.type == RequestType.ACTIVATE:
        # sizes asked for, else keep the country's own, else the product's master sizes
        sizes = requested or [s.id for s in before_sizes] or [s.id for s in product.pack_sizes]
        row.is_available = True
        _set_sizes(db, req.product_id, req.country_id, sizes)
    elif req.type == RequestType.DEACTIVATE:
        row.is_available = False      # pack sizes are kept for a later re-activation
    else:
        _set_sizes(db, req.product_id, req.country_id, requested)

    db.flush()
    db.expire(row)
    after_available, after_sizes = _state(db, req.product_id, req.country_id)
    req.applied_changes = {"before": _snapshot(before_available, before_sizes),
                           "after": _snapshot(after_available, after_sizes)}
    _decide(db, req, reviewer, RequestStatus.APPROVED, remark)
    db.commit()
    return get_request(db, req.id, reviewer)


def reject(db: Session, request_id: int, reviewer: User, remark: str | None) -> ChangeRequest:
    req = _lock_pending(db, request_id)
    _decide(db, req, reviewer, RequestStatus.REJECTED, remark)   # the catalogue is not touched
    db.commit()
    return get_request(db, req.id, reviewer)


def _set_sizes(db: Session, product_id: int, country_id: int, size_ids: list[int]) -> None:
    db.execute(delete(CountryPackSize).where(CountryPackSize.product_id == product_id,
                                             CountryPackSize.country_id == country_id))
    db.add_all(CountryPackSize(product_id=product_id, country_id=country_id, pack_size_id=i) for i in size_ids)
