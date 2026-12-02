import re
from datetime import datetime
from uuid import UUID

from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    field_validator,
    model_validator,
)


class ProjectCreate(BaseModel):
    name: str = Field(min_length=2, max_length=150)
    slug: str = Field(min_length=3, max_length=100)
    description: str | None = None

    model_config = ConfigDict(extra="forbid")

    @field_validator("name")
    @classmethod
    def normalize_name(cls, value: str) -> str:
        value = value.strip()

        if not value:
            raise ValueError("Project name cannot be empty.")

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

    @field_validator("description")
    @classmethod
    def normalize_description(cls, value: str | None) -> str | None:
        if value is None:
            return None

        value = value.strip()
        return value or None


class ProjectUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=150)
    slug: str | None = Field(default=None, min_length=3, max_length=100)
    description: str | None = None

    model_config = ConfigDict(extra="forbid")

    @field_validator("name", mode="before")
    @classmethod
    def normalize_name(cls, value):
        if value is None:
            raise ValueError("Project name cannot be null.")

        value = value.strip()

        if not value:
            raise ValueError("Project name cannot be empty.")

        return value

    @field_validator("slug", mode="before")
    @classmethod
    def normalize_slug(cls, value):
        if value is None:
            raise ValueError("Project slug cannot be null.")

        return value.strip().lower()

    @field_validator("slug")
    @classmethod
    def validate_slug(cls, value):
        if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", value):
            raise ValueError(
                "Slug must contain lowercase letters, numbers, and single hyphens only."
            )

        return value

    @field_validator("description")
    @classmethod
    def normalize_description(cls, value):
        if value is None:
            return None

        value = value.strip()
        return value or None

    @model_validator(mode="after")
    def validate_at_least_one_field(self):
        if not self.model_fields_set:
            raise ValueError("At least one field must be provided.")

        return self


class ProjectResponse(BaseModel):
    id: UUID
    organization_id: UUID
    name: str
    slug: str
    description: str | None
    status: str
    created_by: UUID
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ProjectMemberCreate(BaseModel):
    user_id: UUID
    role: str = "member"

    model_config = ConfigDict(extra="forbid")

    @field_validator("role")
    @classmethod
    def validate_role(cls, value: str) -> str:
        if value not in {"manager", "member"}:
            raise ValueError("Role must be 'manager' or 'member'.")

        return value


class ProjectMemberResponse(BaseModel):
    id: UUID
    organization_id: UUID
    project_id: UUID
    user_id: UUID
    full_name: str
    email: EmailStr
    role: str
    added_by: UUID
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
