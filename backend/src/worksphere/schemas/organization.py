import re
from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    field_validator,
    model_validator,
)


class OrganizationCreate(BaseModel):
    name: str = Field(min_length=2, max_length=150)
    slug: str = Field(min_length=3, max_length=100)
    admin_email: EmailStr

    model_config = ConfigDict(extra="forbid")

    @field_validator("name")
    @classmethod
    def normalize_name(cls, value: str) -> str:
        value = value.strip()

        if not value:
            raise ValueError("Organization name cannot be empty.")

        return value

    @field_validator("slug", mode="before")
    @classmethod
    def normalize_slug(cls, value: str) -> str:
        if not isinstance(value, str):
            return value

        return value.strip().lower()

    @field_validator("slug")
    @classmethod
    def validate_slug(cls, value: str) -> str:
        if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", value):
            raise ValueError(
                "Slug must contain lowercase letters, numbers, and single hyphens only."
            )

        return value

    @field_validator("admin_email")
    @classmethod
    def normalize_admin_email(cls, value: str) -> str:
        return value.strip().lower()


class OrganizationResponse(BaseModel):
    id: UUID
    name: str
    slug: str
    is_active: bool
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ActiveOrganizationMembershipResponse(BaseModel):
    organization_id: UUID
    role: str


class OrganizationMemberResponse(BaseModel):
    user_id: UUID
    full_name: str
    email: EmailStr
    role: str


class EligibleOrganizationUserResponse(BaseModel):
    user_id: UUID
    full_name: str
    email: EmailStr


class OrganizationMemberCreate(BaseModel):
    email: EmailStr
    role: Literal["manager", "employee"]

    model_config = ConfigDict(extra="forbid")

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        return value.strip().lower()


class OrganizationUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=150)
    slug: str | None = Field(default=None, min_length=3, max_length=100)

    model_config = ConfigDict(extra="forbid")

    @field_validator("name")
    @classmethod
    def normalize_update_name(cls, value: str | None) -> str | None:
        if value is None:
            return value

        value = value.strip()

        if not value:
            raise ValueError("Organization name cannot be empty.")

        return value

    @field_validator("slug", mode="before")
    @classmethod
    def normalize_update_slug(cls, value: str | None) -> str | None:
        if isinstance(value, str):
            return value.strip().lower()

        return value

    @field_validator("slug")
    @classmethod
    def validate_update_slug(cls, value: str | None) -> str | None:
        if value is not None and not re.fullmatch(
            r"[a-z0-9]+(?:-[a-z0-9]+)*",
            value,
        ):
            raise ValueError("Invalid organization slug.")

        return value

    @model_validator(mode="after")
    def validate_update_fields(self):
        if not self.model_fields_set:
            raise ValueError("At least one field must be provided.")

        if "name" in self.model_fields_set and self.name is None:
            raise ValueError("Organization name cannot be null.")

        if "slug" in self.model_fields_set and self.slug is None:
            raise ValueError("Organization slug cannot be null.")

        return self


class OrganizationStatusUpdate(BaseModel):
    is_active: bool

    model_config = ConfigDict(extra="forbid")
