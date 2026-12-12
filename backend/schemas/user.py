from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from schemas.common import PaginationMeta


class UserBase(BaseModel):
    username: str = Field(
        ...,
        min_length=3,
        max_length=50,
        description="Unique username",
        examples=["adomas"],
    )
    email: EmailStr = Field(
        ...,
        description="Unique email address",
        examples=["adomas@example.com"],
    )
    role: Literal["viewer", "creator", "admin"] = Field(
        default="creator",
        description="User role ('viewer', 'creator', 'admin')",
        examples=["admin"],
    )


class UserUpdate(BaseModel):
    username: str = Field(..., min_length=3, max_length=50, examples=["adomas"])
    email: EmailStr = Field(..., examples=["adomas@example.com"])
    role: Literal["viewer", "creator", "admin"] = Field(
        default="creator", examples=["admin"]
    )


class UserResponse(UserBase):
    id: int = Field(..., examples=[1])
    is_totp_enabled: bool = Field(default=False, examples=[False])
    created_at: datetime
    updated_at: datetime
    links: dict[str, str] = Field(
        default_factory=dict,
        description="HATEOAS hypermedia links",
        examples=[{"self": "/users/1"}],
    )

    model_config = ConfigDict(from_attributes=True)


class UserListResponse(BaseModel):
    users: list[UserResponse]
    pagination: PaginationMeta
    links: dict[str, str] = Field(
        default_factory=dict,
        description="HATEOAS pagination links",
        examples=[{"self": "/users?limit=10&offset=0"}],
    )
