"""Settings come from environment variables (or backend/.env). Nothing secret is
hard-coded: the app refuses to start without DATABASE_URL and JWT_SECRET."""
from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    database_url: str
    jwt_secret: str = Field(min_length=32)
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 480
    # comma-separated list of frontend origins allowed to call the API
    cors_origins: str = "http://localhost:5174"
    # password given to the seeded demo users (scripts/seed.py only)
    seed_password: str = "Password@123"
    # bcrypt cost; the test suite lowers it to 4 so it runs quickly
    bcrypt_rounds: int = Field(default=12, ge=4, le=15)

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
