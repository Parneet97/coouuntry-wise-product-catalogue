"""Seed data from the assessment brief. Safe to run more than once: rows are
looked up by their natural key and only created when missing, so an existing
database is never overwritten.

Country availability is not specified in the brief; the seed sets a varied
starting point so every screen has something to show (see README, Assumptions):
  Ghana   all four products, in all their pack sizes
  Kenya   Basmati Rice (1 kg) and Turmeric Powder (200 g, 450 g)
  Uganda  IR 64 Rice (50 kg) and Red Chilli Powder (200 g)
"""
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.models import (Category, Country, CountryPackSize, PackSize, Product, ProductCountry, ProductPackSize,
                        ProductStatus, Role, Subcategory, User)

COUNTRIES = [("GH", "Ghana"), ("KE", "Kenya"), ("UG", "Uganda")]
PACK_SIZES = [("200 g", 200), ("450 g", 450), ("1 kg", 1_000), ("25 kg", 25_000), ("50 kg", 50_000)]
USERS = [  # email, name, role, country code
    ("superadmin@example.com", "Super Admin", Role.SUPER_ADMIN, None),
    ("ghana.admin@example.com", "Ghana Admin", Role.COUNTRY_ADMIN, "GH"),
    ("kenya.admin@example.com", "Kenya Admin", Role.COUNTRY_ADMIN, "KE"),
    ("uganda.admin@example.com", "Uganda Admin", Role.COUNTRY_ADMIN, "UG"),
]
CATEGORIES = {"Grains & Cereals": ["Rice"], "Spices": ["Turmeric", "Red Chilli"]}
PRODUCTS = [  # name, sku, category, subcategory, pack sizes, description
    ("Basmati Rice", "GRN-RICE-BAS-001", "Grains & Cereals", "Rice", ["1 kg", "25 kg"],
     "Long-grain aromatic rice, aged for a fluffy, non-sticky texture."),
    ("IR 64 Rice", "GRN-RICE-IR64-001", "Grains & Cereals", "Rice", ["25 kg", "50 kg"],
     "Medium-grain everyday rice, ideal for bulk and food-service use."),
    ("Turmeric Powder", "SPC-TUR-001", "Spices", "Turmeric", ["200 g", "450 g"],
     "Finely ground turmeric with a deep golden colour and earthy aroma."),
    ("Red Chilli Powder", "SPC-CHL-001", "Spices", "Red Chilli", ["200 g", "450 g"],
     "Bright red chilli powder with balanced heat for everyday cooking."),
]
AVAILABILITY = {  # country → {product sku: pack sizes}
    "GH": {"GRN-RICE-BAS-001": ["1 kg", "25 kg"], "GRN-RICE-IR64-001": ["25 kg", "50 kg"],
           "SPC-TUR-001": ["200 g", "450 g"], "SPC-CHL-001": ["200 g", "450 g"]},
    "KE": {"GRN-RICE-BAS-001": ["1 kg"], "SPC-TUR-001": ["200 g", "450 g"]},
    "UG": {"GRN-RICE-IR64-001": ["50 kg"], "SPC-CHL-001": ["200 g"]},
}


def _get_or_create(db: Session, model, defaults: dict | None = None, **keys):
    obj = db.scalar(select(model).filter_by(**keys))
    if obj is None:
        obj = model(**keys, **(defaults or {}))
        db.add(obj)
        db.flush()
        return obj, True
    return obj, False


def seed(db: Session, password: str) -> dict:
    created = {"countries": 0, "pack_sizes": 0, "users": 0, "categories": 0, "products": 0}
    countries = {}
    for code, name in COUNTRIES:
        countries[code], new = _get_or_create(db, Country, {"name": name}, code=code)
        created["countries"] += new
    sizes = {}
    for label, grams in PACK_SIZES:
        sizes[label], new = _get_or_create(db, PackSize, {"grams": grams}, label=label)
        created["pack_sizes"] += new
    pw_hash = hash_password(password)
    for email, name, role, code in USERS:
        _, new = _get_or_create(db, User, {"full_name": name, "role": role, "password_hash": pw_hash,
                                           "country_id": countries[code].id if code else None}, email=email)
        created["users"] += new
    subs = {}
    for cat_name, sub_names in CATEGORIES.items():
        cat, new = _get_or_create(db, Category, name=cat_name)
        created["categories"] += new
        for sub_name in sub_names:
            subs[(cat_name, sub_name)], _ = _get_or_create(db, Subcategory, category_id=cat.id, name=sub_name)

    for name, sku, cat_name, sub_name, size_labels, description in PRODUCTS:
        if db.scalar(select(Product).where(Product.sku == sku, Product.deleted_at.is_(None))):
            continue
        sub = subs[(cat_name, sub_name)]
        product = Product(name=name, sku=sku, description=description, category_id=sub.category_id,
                          subcategory_id=sub.id, status=ProductStatus.ACTIVE)
        db.add(product)
        db.flush()
        db.add_all(ProductPackSize(product_id=product.id, pack_size_id=sizes[s].id) for s in size_labels)
        db.flush()
        for code, by_sku in AVAILABILITY.items():
            if sku in by_sku:
                db.add(ProductCountry(product_id=product.id, country_id=countries[code].id, is_available=True))
                db.flush()
                db.add_all(CountryPackSize(product_id=product.id, country_id=countries[code].id,
                                           pack_size_id=sizes[s].id) for s in by_sku[sku])
        created["products"] += 1
    db.commit()
    return created
