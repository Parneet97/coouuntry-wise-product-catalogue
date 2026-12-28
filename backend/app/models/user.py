from datetime import datetime

from sqlalchemy import Boolean, CheckConstraint, DateTime, ForeignKey, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.catalog import Country
from app.models.enums import Role, db_enum


class User(Base):
    __tablename__ = "users"
    __table_args__ = (
        # a Country Admin always has a country; a Super Admin never has one
        CheckConstraint("(role = 'super_admin' AND country_id IS NULL) OR "
                        "(role = 'country_admin' AND country_id IS NOT NULL)", name="role_country"),
        CheckConstraint("email = lower(email)", name="email_lower"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True)
    full_name: Mapped[str] = mapped_column(String(120))
    password_hash: Mapped[str] = mapped_column(String(255))
    role: Mapped[Role] = mapped_column(db_enum(Role, "user_role"))
    country_id: Mapped[int | None] = mapped_column(ForeignKey("countries.id", ondelete="RESTRICT"), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    country: Mapped[Country | None] = relationship()

    @property
    def is_super_admin(self) -> bool:
        return self.role == Role.SUPER_ADMIN
