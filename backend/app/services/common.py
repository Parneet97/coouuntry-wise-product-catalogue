"""Errors the services raise (mapped to HTTP status codes in app/main.py) and
small query helpers."""
from sqlalchemy import Select, func, select
from sqlalchemy.orm import Session


class DomainError(Exception):
    status_code = 400

    def __init__(self, message: str):
        super().__init__(message)
        self.message = message


class NotFound(DomainError):
    status_code = 404


class Conflict(DomainError):
    """The request is valid but clashes with the current state (409)."""
    status_code = 409


class Invalid(DomainError):
    """The request refers to something that doesn't fit (422)."""
    status_code = 422


def paginate(db: Session, stmt: Select, page: int, page_size: int) -> tuple[list, int]:
    total = db.scalar(select(func.count()).select_from(stmt.order_by(None).subquery())) or 0
    items = list(db.scalars(stmt.limit(page_size).offset((page - 1) * page_size)).unique())
    return items, total


def like(term: str) -> str:
    """A safe ILIKE pattern for user text (escapes % and _)."""
    escaped = term.strip().replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return f"%{escaped}%"
