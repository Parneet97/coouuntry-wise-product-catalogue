"""Master data: countries, pack sizes, categories, and the master product record."""
from datetime import datetime

from sqlalchemy import (CheckConstraint, DateTime, ForeignKey, ForeignKeyConstraint, Index, Integer,
                        String, Text, UniqueConstraint, text)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin
from app.models.enums import ProductStatus, db_enum


class Country(Base):
    __tablename__ = "countries"

    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(2), unique=True)      # ISO 3166-1 alpha-2, e.g. GH
    name: Mapped[str] = mapped_column(String(80), unique=True)


class PackSize(Base):
    """Fixed master list. `grams` gives a natural sort order (200 g < 1 kg < 25 kg)."""
    __tablename__ = "pack_sizes"
    __table_args__ = (CheckConstraint("grams > 0", name="grams_positive"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    label: Mapped[str] = mapped_column(String(20), unique=True)
    grams: Mapped[int] = mapped_column(Integer, unique=True)


class Category(Base):
    __tablename__ = "categories"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(80), unique=True)

    subcategories: Mapped[list["Subcategory"]] = relationship(
        back_populates="category", order_by="Subcategory.name", cascade="all, delete-orphan")


class Subcategory(Base):
    __tablename__ = "subcategories"
    __table_args__ = (
        UniqueConstraint("category_id", "name", name="uq_subcategories_category_name"),
        # target of products' composite FK (see Product): lets the database itself
        # guarantee that a product's subcategory belongs to the product's category
        UniqueConstraint("id", "category_id", name="uq_subcategories_id_category"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    category_id: Mapped[int] = mapped_column(ForeignKey("categories.id", ondelete="CASCADE"))
    name: Mapped[str] = mapped_column(String(80))

    category: Mapped[Category] = relationship(back_populates="subcategories")


class ProductPackSize(Base):
    """The pack sizes a product is made in (master). Country pack sizes must be a
    subset of these — enforced by a foreign key from country_pack_sizes."""
    __tablename__ = "product_pack_sizes"

    product_id: Mapped[int] = mapped_column(ForeignKey("products.id", ondelete="CASCADE"), primary_key=True)
    pack_size_id: Mapped[int] = mapped_column(ForeignKey("pack_sizes.id", ondelete="RESTRICT"), primary_key=True)


class Product(TimestampMixin, Base):
    __tablename__ = "products"
    __table_args__ = (
        # subcategory (optional) must belong to the product's category
        ForeignKeyConstraint(["subcategory_id", "category_id"], ["subcategories.id", "subcategories.category_id"],
                             name="fk_products_subcategory_in_category", ondelete="RESTRICT"),
        # SKU is unique among products that are not deleted (a deleted product's
        # SKU can be reused); stored upper-case, so the check is case-insensitive
        Index("uq_products_sku_live", "sku", unique=True, postgresql_where=text("deleted_at IS NULL")),
        CheckConstraint("sku = upper(sku)", name="sku_upper"),
        CheckConstraint("length(trim(name)) > 0", name="name_not_blank"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(150))
    sku: Mapped[str] = mapped_column(String(40))
    description: Mapped[str] = mapped_column(Text, default="")
    category_id: Mapped[int] = mapped_column(ForeignKey("categories.id", ondelete="RESTRICT"), index=True)
    subcategory_id: Mapped[int | None] = mapped_column(Integer, nullable=True, index=True)
    status: Mapped[ProductStatus] = mapped_column(db_enum(ProductStatus, "product_status"), default=ProductStatus.ACTIVE)
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    category: Mapped[Category] = relationship()
    subcategory: Mapped["Subcategory | None"] = relationship(
        primaryjoin="Product.subcategory_id == Subcategory.id", foreign_keys=[subcategory_id], viewonly=True)
    pack_sizes: Mapped[list[PackSize]] = relationship(
        secondary="product_pack_sizes", order_by=PackSize.grams, viewonly=True)
