"""Human-confirmed reservation persistence agent."""

from typing import Any

from google.adk.agents import LlmAgent

from ...tools import (
    cancel_reservation,
    cancel_reservations,
    create_reservation,
    create_reservations,
    get_reservations,
)
from ..prompts import RESERVATION_INSTRUCTION


def reservation_requires_confirmation(**kwargs) -> bool:
    """Require approval only for a new database write."""
    required_fields = {
        "employee_email",
        "room_name",
        "title",
        "start_time",
        "end_time",
        "duration_minutes",
        "attendee_count",
    }
    return not required_fields.issubset(kwargs)


def mark_booking_request_complete( #After tool returns, callback runs, It marks complete for confirmed, cancelled, partial, or rejected
    tool: Any,
    args: dict[str, Any],
    tool_context: Any,
    tool_response: dict[str, Any],
) -> None:
    """Mark raw request context reusable only until a write/cancel succeeds."""
    del tool, args
    if tool_response.get("status") in {"confirmed", "cancelled", "partial", "rejected"}:
        tool_context.state["booking_request_complete"] = True
    return None


def create_reservation_agent(model: str) -> LlmAgent:
    """Create the write agent that persists confirmed reservations."""
    return LlmAgent(
        name="reservation_creator",
        model=model,
        instruction=RESERVATION_INSTRUCTION,
        tools=[
            create_reservation,
            create_reservations,
            cancel_reservation,
            cancel_reservations,
            get_reservations,
        ],
        after_tool_callback=mark_booking_request_complete,
        output_key="reservation_result",
        mode="single_turn",
    )
