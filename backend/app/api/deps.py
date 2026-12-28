"""Authentication and role checks, used as FastAPI dependencies. Access control
lives here, on the server: hiding a button in the UI is never relied on."""
from typing import Annotated

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.security import decode_access_token
from app.db.session import get_db
from app.models import Role, User

bearer = HTTPBearer(auto_error=False)
DB = Annotated[Session, Depends(get_db)]


def get_current_user(db: DB, creds: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)]) -> User:
    unauthorized = HTTPException(status.HTTP_401_UNAUTHORIZED, "Not signed in or session expired",
                                 headers={"WWW-Authenticate": "Bearer"})
    if creds is None:
        raise unauthorized
    try:
        payload = decode_access_token(creds.credentials)
        user_id = int(payload["sub"])
    except (jwt.PyJWTError, KeyError, ValueError):
        raise unauthorized
    user = db.get(User, user_id)
    if user is None or not user.is_active:
        raise unauthorized
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]


def require_super_admin(user: CurrentUser) -> User:
    if user.role != Role.SUPER_ADMIN:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Only the Super Admin can do this")
    return user


def require_country_admin(user: CurrentUser) -> User:
    if user.role != Role.COUNTRY_ADMIN:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Only a Country Admin can do this")
    return user


SuperAdmin = Annotated[User, Depends(require_super_admin)]
CountryAdmin = Annotated[User, Depends(require_country_admin)]


def scoped_country_id(user: User, requested: int | None) -> int | None:
    """The country a user may look at. A Country Admin is always held to their
    own country (asking for another one is refused); a Super Admin may pick any
    country or none (= all)."""
    if user.role == Role.SUPER_ADMIN:
        return requested
    if requested is not None and requested != user.country_id:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "You can only access your own country")
    return user.country_id
