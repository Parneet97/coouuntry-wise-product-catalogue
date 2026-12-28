import enum

from sqlalchemy import Enum


class Role(str, enum.Enum):
    SUPER_ADMIN = "super_admin"
    COUNTRY_ADMIN = "country_admin"


class ProductStatus(str, enum.Enum):
    ACTIVE = "active"
    INACTIVE = "inactive"


class RequestType(str, enum.Enum):
    ACTIVATE = "activate"
    DEACTIVATE = "deactivate"
    CHANGE_PACK_SIZES = "change_pack_sizes"


class RequestStatus(str, enum.Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"


def db_enum(enum_cls: type[enum.Enum], name: str) -> Enum:
    """Stored as VARCHAR + CHECK constraint (not a Postgres ENUM type), so adding
    a value later is a simple constraint change. Values are the lowercase strings."""
    return Enum(enum_cls, name=name, native_enum=False, length=20, create_constraint=True,
                validate_strings=True, values_callable=lambda e: [m.value for m in e])
