from pydantic import BaseModel, Field, field_validator

from app.models.enums import Role
from app.schemas.common import CountryOut, ORM


class LoginIn(BaseModel):
    email: str = Field(min_length=3, max_length=255)
    password: str = Field(min_length=1, max_length=128)

    @field_validator("email")
    @classmethod
    def normalise(cls, v: str) -> str:
        v = v.strip().lower()
        if "@" not in v:
            raise ValueError("Enter a valid email address")
        return v


class UserOut(ORM):
    id: int
    email: str
    full_name: str
    role: Role
    country: CountryOut | None


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut
