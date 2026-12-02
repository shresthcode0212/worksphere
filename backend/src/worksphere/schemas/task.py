from datetime import datetime
from uuid import UUID

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
    model_validator,
)


class TaskCreate(BaseModel):
    title: str = Field(min_length=2, max_length=200)
    description: str | None = None
    assigned_to: UUID | None = None
    priority: str = "medium"
    due_date: datetime | None = None

    model_config = ConfigDict(extra="forbid")

    @field_validator("title")
    @classmethod
    def normalize_title(cls, value: str) -> str:
        value = value.strip()

        if not value:
            raise ValueError("Task title cannot be empty.")

        return value

    @field_validator("description")
    @classmethod
    def normalize_description(cls, value: str | None) -> str | None:
        if value is None:
            return None

        value = value.strip()
        return value or None

    @field_validator("priority")
    @classmethod
    def validate_priority(cls, value: str) -> str:
        if value not in {"low", "medium", "high", "urgent"}:
            raise ValueError("Priority must be low, medium, high, or urgent.")

        return value


class TaskUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=2, max_length=200)
    description: str | None = None
    assigned_to: UUID | None = None
    status: str | None = None
    priority: str | None = None
    due_date: datetime | None = None

    model_config = ConfigDict(extra="forbid")

    @field_validator("title", mode="before")
    @classmethod
    def normalize_title(cls, value):
        if value is None:
            raise ValueError("Task title cannot be null.")

        if not isinstance(value, str):
            return value

        value = value.strip()

        if not value:
            raise ValueError("Task title cannot be empty.")

        return value

    @field_validator("description")
    @classmethod
    def normalize_description(cls, value):
        if value is None:
            return None

        value = value.strip()
        return value or None

    @field_validator("status")
    @classmethod
    def validate_status(cls, value):
        if value is None:
            raise ValueError("Task status cannot be null.")

        if value not in {"todo", "in_progress", "in_review", "completed"}:
            raise ValueError("Invalid task status.")

        return value

    @field_validator("priority")
    @classmethod
    def validate_priority(cls, value):
        if value is None:
            raise ValueError("Task priority cannot be null.")

        if value not in {"low", "medium", "high", "urgent"}:
            raise ValueError("Invalid task priority.")

        return value

    @model_validator(mode="after")
    def validate_at_least_one_field(self):
        if not self.model_fields_set:
            raise ValueError("At least one field must be provided.")

        return self


class TaskResponse(BaseModel):
    id: UUID
    organization_id: UUID
    project_id: UUID
    title: str
    description: str | None
    assigned_to: UUID | None
    created_by: UUID
    status: str
    priority: str
    due_date: datetime | None
    completed_at: datetime | None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
