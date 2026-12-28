"""Tests run against a separate database (TEST_DATABASE_URL), built with the
real Alembic migration and wiped + re-seeded before every test."""
import os

TEST_DB = os.environ.get("TEST_DATABASE_URL",
                         "postgresql+psycopg://catalogue:catalogue@localhost:5544/catalogue_test")
os.environ["DATABASE_URL"] = TEST_DB          # before the app reads its settings
os.environ.setdefault("JWT_SECRET", "test-secret-test-secret-test-secret-1234")
os.environ["BCRYPT_ROUNDS"] = "4"             # real bcrypt, low cost: keeps the suite fast

import pytest  # noqa: E402
from alembic import command  # noqa: E402
from alembic.config import Config  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import create_engine, text  # noqa: E402

from app.db.base import Base  # noqa: E402
from app.db.session import SessionLocal  # noqa: E402
from app.main import app  # noqa: E402
from app.seed import seed  # noqa: E402

PASSWORD = "Password@123"
BACKEND = os.path.dirname(os.path.dirname(__file__))


@pytest.fixture(scope="session", autouse=True)
def schema():
    engine = create_engine(TEST_DB)
    with engine.begin() as conn:
        conn.execute(text("DROP SCHEMA public CASCADE; CREATE SCHEMA public"))
    cfg = Config(os.path.join(BACKEND, "alembic.ini"))
    cfg.set_main_option("script_location", os.path.join(BACKEND, "alembic"))
    command.upgrade(cfg, "head")
    yield
    engine.dispose()


@pytest.fixture(autouse=True)
def fresh_data():
    tables = ", ".join(t.name for t in Base.metadata.sorted_tables)
    with SessionLocal() as db:
        db.execute(text(f"TRUNCATE {tables} RESTART IDENTITY CASCADE"))
        db.commit()
        seed(db, PASSWORD)


@pytest.fixture
def client():
    return TestClient(app)


def login(client, email: str) -> dict:
    r = client.post("/api/auth/login", json={"email": email, "password": PASSWORD})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


@pytest.fixture
def su(client):
    return login(client, "superadmin@example.com")


@pytest.fixture
def ghana(client):
    return login(client, "ghana.admin@example.com")


@pytest.fixture
def kenya(client):
    return login(client, "kenya.admin@example.com")


@pytest.fixture
def ids(client):
    """Look up seeded ids by name so tests read clearly."""
    lk = client.get("/api/lookups").json()
    su = login(client, "superadmin@example.com")
    products = client.get("/api/products", headers=su).json()["items"]
    return {
        "country": {c["code"]: c["id"] for c in lk["countries"]},
        "size": {p["label"]: p["id"] for p in lk["pack_sizes"]},
        "category": {c["name"]: c["id"] for c in lk["categories"]},
        "sub": {s["name"]: s["id"] for c in lk["categories"] for s in c["subcategories"]},
        "product": {p["name"]: p["id"] for p in products},
    }
