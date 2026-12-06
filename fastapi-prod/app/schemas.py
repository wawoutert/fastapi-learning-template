"""Pydantic schemas = the public API contract.

Keep them separate from the ORM models: the database shape and the API shape evolve
independently, and you never accidentally expose a column like `hashed_password`.
"""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


class ORMModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


# ---- Auth / users ----
class UserCreate(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class UserRead(ORMModel):
    id: int
    email: EmailStr
    is_active: bool
    created_at: datetime


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"  # noqa: S105 (not a secret)


# ---- Tasks ----
class TaskCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=5000)


class TaskUpdate(BaseModel):
    """PATCH semantics: only fields the client actually sent are changed."""

    title: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=5000)  # null = clear it
    done: bool | None = None

    @field_validator("title", "done")
    @classmethod
    def _not_null_if_sent(cls, value):
        # Only runs for fields the client actually sent (omitted fields aren't validated),
        # so this rejects an explicit `null` without breaking "leave it unchanged".
        if value is None:
            raise ValueError("may not be null")
        return value


class TaskRead(ORMModel):
    id: int
    title: str
    description: str | None
    done: bool
    created_at: datetime
    updated_at: datetime


class Page[T](BaseModel):
    items: list[T]
    total: int
    limit: int
    offset: int
