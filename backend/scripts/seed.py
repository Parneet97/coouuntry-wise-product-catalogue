"""Load the seed data (from the backend folder):

    python -m scripts.seed            add whatever is missing; never overwrites
    python -m scripts.seed --reset    WIPE every table first, then seed (demo reset)

Demo users get the password in SEED_PASSWORD (default Password@123)."""
import sys

from sqlalchemy import text

import app.models  # noqa: F401
from app.core.config import get_settings
from app.db.base import Base
from app.db.session import SessionLocal
from app.seed import seed


def main() -> None:
    reset = "--reset" in sys.argv[1:]
    with SessionLocal() as db:
        if reset:
            tables = ", ".join(t.name for t in Base.metadata.sorted_tables)
            db.execute(text(f"TRUNCATE {tables} RESTART IDENTITY CASCADE"))
            db.commit()
            print("All catalogue data removed.")
        created = seed(db, get_settings().seed_password)
    print("Seed complete. Created:", ", ".join(f"{k} {v}" for k, v in created.items()))


if __name__ == "__main__":
    main()
