from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError

from app.api.routes import auth, availability, products, public, requests
from app.core.config import get_settings
from app.services.common import DomainError


def create_app() -> FastAPI:
    app = FastAPI(title="Country-Wise Product Catalogue API", version="1.0.0")
    app.add_middleware(CORSMiddleware, allow_origins=get_settings().cors_origin_list, allow_credentials=False,
                       allow_methods=["*"], allow_headers=["Authorization", "Content-Type"])

    for r in (auth.router, public.router, products.router, availability.router, requests.router):
        app.include_router(r, prefix="/api")

    @app.exception_handler(DomainError)
    async def domain_error(_: Request, exc: DomainError):
        return JSONResponse(status_code=exc.status_code, content={"detail": exc.message})

    @app.exception_handler(IntegrityError)
    async def integrity_error(_: Request, exc: IntegrityError):
        # last line of defence: a database constraint caught what the checks missed
        return JSONResponse(status_code=status.HTTP_409_CONFLICT,
                            content={"detail": "This change conflicts with existing data. Refresh and try again."})

    @app.exception_handler(RequestValidationError)
    async def validation_error(_: Request, exc: RequestValidationError):
        # one readable message per field: {"detail": "...", "errors": {"sku": "..."}}
        errors = {}
        for e in exc.errors():
            field = ".".join(str(p) for p in e["loc"] if p not in ("body", "query", "path")) or "request"
            errors.setdefault(field, e["msg"].removeprefix("Value error, "))
        first = next(iter(errors.items()))
        return JSONResponse(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                            content={"detail": f"{first[0]}: {first[1]}" if first[0] != "request" else first[1],
                                     "errors": errors})

    @app.get("/api/health", tags=["health"])
    def health():
        return {"status": "ok"}

    return app


app = create_app()
