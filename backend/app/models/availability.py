"""Country-specific layer over the master product — never a copy of it.

product_countries      one row per (product, country): Available / Unavailable
country_pack_sizes     the pack sizes sold in that country

Only approved change requests write here (services/requests.py)."""
from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, ForeignKeyConstraint, Integer, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.catalog import PackSize


class ProductCountry(Base):
    __tablename__ = "product_countries"

    product_id: Mapped[int] = mapped_column(ForeignKey("products.id", ondelete="CASCADE"), primary_key=True)
    country_id: Mapped[int] = mapped_column(ForeignKey("countries.id", ondelete="RESTRICT"), primary_key=True, index=True)
    is_available: Mapped[bool] = mapped_column(Boolean, default=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    pack_sizes: Mapped[list[PackSize]] = relationship(
        secondary="country_pack_sizes",
        primaryjoin="and_(ProductCountry.product_id == CountryPackSize.product_id, "
                    "ProductCountry.country_id == CountryPackSize.country_id)",
        secondaryjoin="CountryPackSize.pack_size_id == PackSize.id",
        order_by=PackSize.grams, viewonly=True)


class CountryPackSize(Base):
    __tablename__ = "country_pack_sizes"
    __table_args__ = (
        ForeignKeyConstraint(["product_id", "country_id"],
                             ["product_countries.product_id", "product_countries.country_id"],
                             name="fk_country_pack_sizes_product_country", ondelete="CASCADE"),
        # a country can only sell pack sizes the product is made in: removing a
        # size from the master product removes it from every country too
        ForeignKeyConstraint(["product_id", "pack_size_id"],
                             ["product_pack_sizes.product_id", "product_pack_sizes.pack_size_id"],
                             name="fk_country_pack_sizes_master_pack_size", ondelete="CASCADE"),
    )

    product_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    country_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    pack_size_id: Mapped[int] = mapped_column(ForeignKey("pack_sizes.id", ondelete="RESTRICT"), primary_key=True)
