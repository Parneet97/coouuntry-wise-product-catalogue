"""Import every model here so Alembic and the app see the whole schema."""
from app.models.availability import CountryPackSize, ProductCountry
from app.models.catalog import Category, Country, PackSize, Product, ProductPackSize, Subcategory
from app.models.enums import ProductStatus, RequestStatus, RequestType, Role
from app.models.request import ChangeRequest, ChangeRequestPackSize, RequestEvent
from app.models.user import User

__all__ = [
    "Category", "ChangeRequest", "ChangeRequestPackSize", "Country", "CountryPackSize", "PackSize", "Product",
    "ProductCountry", "ProductPackSize", "ProductStatus", "RequestEvent", "RequestStatus", "RequestType",
    "Role", "Subcategory", "User",
]
