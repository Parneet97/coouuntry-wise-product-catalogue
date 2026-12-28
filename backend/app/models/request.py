"""Maker–checker change requests and their audit trail."""
from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, String, Text, func, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.catalog import Country, PackSize, Product
from app.models.enums import RequestStatus, RequestType, db_enum
from app.models.user import User


class ChangeRequest(Base):
    __tablename__ = "change_requests"
    __table_args__ = (
        # at most ONE pending request per product per country: two pending
        # requests could contradict each other (activate + deactivate)
        Index("uq_change_requests_one_pending", "product_id", "country_id", unique=True,
              postgresql_where=text("status = 'pending'")),
        # a decided request always records who decided it and when
        CheckConstraint("(status = 'pending' AND reviewed_at IS NULL AND reviewed_by_id IS NULL) OR "
                        "(status <> 'pending' AND reviewed_at IS NOT NULL AND reviewed_by_id IS NOT NULL)",
                        name="review_fields"),
        Index("ix_change_requests_country_status", "country_id", "status"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id", ondelete="RESTRICT"), index=True)
    country_id: Mapped[int] = mapped_column(ForeignKey("countries.id", ondelete="RESTRICT"))
    type: Mapped[RequestType] = mapped_column(db_enum(RequestType, "request_type"))
    status: Mapped[RequestStatus] = mapped_column(db_enum(RequestStatus, "request_status"), default=RequestStatus.PENDING)
    note: Mapped[str | None] = mapped_column(Text, nullable=True)            # maker's reason
    review_remark: Mapped[str | None] = mapped_column(Text, nullable=True)   # checker's remark
    requested_by_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"))
    reviewed_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    # what approval changed: {"before": {...}, "after": {...}} — the request's own history
    applied_changes: Mapped[dict | None] = mapped_column(JSONB, nullable=True)

    product: Mapped[Product] = relationship()
    country: Mapped[Country] = relationship()
    requested_by: Mapped[User] = relationship(foreign_keys=[requested_by_id])
    reviewed_by: Mapped[User | None] = relationship(foreign_keys=[reviewed_by_id])
    pack_sizes: Mapped[list[PackSize]] = relationship(
        secondary="change_request_pack_sizes", order_by=PackSize.grams, viewonly=True)
    events: Mapped[list["RequestEvent"]] = relationship(
        back_populates="request", order_by="RequestEvent.created_at", cascade="all, delete-orphan")


class ChangeRequestPackSize(Base):
    """Pack sizes asked for (change_pack_sizes, and optionally activate)."""
    __tablename__ = "change_request_pack_sizes"

    request_id: Mapped[int] = mapped_column(ForeignKey("change_requests.id", ondelete="CASCADE"), primary_key=True)
    pack_size_id: Mapped[int] = mapped_column(ForeignKey("pack_sizes.id", ondelete="RESTRICT"), primary_key=True)


class RequestEvent(Base):
    """Audit trail: who submitted / approved / rejected a request, and when."""
    __tablename__ = "request_events"
    __table_args__ = (CheckConstraint("action IN ('submitted', 'approved', 'rejected')", name="action"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    request_id: Mapped[int] = mapped_column(ForeignKey("change_requests.id", ondelete="CASCADE"), index=True)
    action: Mapped[str] = mapped_column(String(20))
    actor_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"))
    remark: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    request: Mapped[ChangeRequest] = relationship(back_populates="events")
    actor: Mapped[User] = relationship()
