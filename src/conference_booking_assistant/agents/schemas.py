"""Structured data exchanged between booking agents."""

from typing import Literal

from pydantic import BaseModel, Field


class CancellationRequest(BaseModel):
    """Normalized reservation cancellation request."""

    complete: bool = False
    missing_fields: list[str] = Field(default_factory=list)
    reservation_id: int | None = None
    employee_email: str | None = None
    room_name: str | None = None
    title: str | None = None
    start_time: str | None = None
    end_time: str | None = None
    attendee_count: int | None = None


class CancellationIntakeResult(CancellationRequest):
    """Cancellation request plus the intake route decided by the model."""

    route: Literal["complete", "missing"] = "missing"


class IntentRoute(BaseModel):
    """Top-level routing decision for the booking assistant."""

    route: Literal["book", "cancel", "other"]
