import uuid

from fastapi_users import schemas
from pydantic import Field


class UserRead(schemas.BaseUser[uuid.UUID]):
    pass


class UserCreate(schemas.BaseUserCreate):
    name: str | None = Field(default=None, min_length=2, max_length=30, pattern=r"^\S(?:.*\S)?$")


class UserUpdate(schemas.BaseUserUpdate):
    pass