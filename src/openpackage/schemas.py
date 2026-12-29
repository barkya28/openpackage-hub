"""Validated request and response models."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator
from semantic_version import Version  # type: ignore[import-untyped]


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=12, max_length=128)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class RefreshRequest(BaseModel):
    refresh_token: str = Field(min_length=40, max_length=200)


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_at: datetime


class UserResponse(BaseModel):
    id: UUID
    email: EmailStr
    roles: list[str]


class DeveloperCreate(BaseModel):
    display_name: str = Field(min_length=2, max_length=120)
    slug: str = Field(pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*$", min_length=2, max_length=80)


class PackageCreate(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    slug: str = Field(pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*$", min_length=2, max_length=140)
    description: str = Field(default="", max_length=10000)
    license_id: str | None = Field(default=None, max_length=80)
    supported_os: list[str] = Field(default_factory=list, max_length=20)
    supported_architectures: list[str] = Field(default_factory=list, max_length=20)


class PackageUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=120)
    description: str | None = Field(default=None, max_length=10000)
    license_id: str | None = Field(default=None, max_length=80)
    supported_os: list[str] | None = Field(default=None, max_length=20)
    supported_architectures: list[str] | None = Field(default=None, max_length=20)


class PackageResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    slug: str
    description: str
    license_id: str | None
    supported_os: list[str]
    supported_architectures: list[str]
    is_archived: bool


class ReleaseCreate(BaseModel):
    version: str = Field(min_length=5, max_length=64)
    channel: str = Field(default="stable", pattern=r"^(stable|beta|edge)$")
    release_notes: str = Field(default="", max_length=20000)

    @field_validator("version")
    @classmethod
    def validate_semver(cls, value: str) -> str:
        try:
            Version(value, partial=False)
        except ValueError as error:
            raise ValueError("version must follow semantic versioning 2.0.0") from error
        return value


class ReleaseResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    version: str
    channel: str
    status: str
    release_notes: str
    published_at: datetime | None
