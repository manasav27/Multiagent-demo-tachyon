"""Small workflow function nodes for booking orchestration."""

from typing import Any

from google.adk.agents.context import Context
from google.adk.events.event import Event
from google.adk.workflow import FunctionNode


def _current_user_text(ctx: Context) -> str:
    parts = getattr(ctx.user_content, "parts", None) or []
    return " ".join(part.text for part in parts if getattr(part, "text", None)).strip()


def route_booking_request(ctx: Context, node_input: Any) -> Event:
    """Start the booking graph without parsing the user's natural language."""
    del node_input
    user_request = _current_user_text(ctx) # it reads the latest user request from the context
    request_completed = bool(ctx.state.get("booking_request_complete")) #It checks if previous request was completed
    previous_request = "" if request_completed else str(
        ctx.state.get("booking_request_text") or ""
    ).strip()
    merged_request = ( #It merges previous unfinished request + current request:
        f"{previous_request}\n{user_request}".strip() if previous_request else user_request
    )
    if request_completed:
        ctx.state["booking_request"] = {}
        ctx.state["access_result"] = {}
        ctx.state["availability_result"] = {}
        ctx.state["duration_result"] = {}
        ctx.state["booking_request_complete"] = False
    else:
        ctx.state.setdefault("booking_request", {})
        ctx.state.setdefault("access_result", {})
        ctx.state.setdefault("availability_result", {})
        ctx.state.setdefault("duration_result", {})
    ctx.state.setdefault("reservation_result", {})
    ctx.state["latest_user_request_text"] = user_request
    ctx.state["booking_request_text"] = merged_request
    return Event(output=user_request, route="complete")


def create_booking_route_node() -> FunctionNode:
    """Create the lightweight routing node used before specialist agents."""
    return FunctionNode(func=route_booking_request, name="route_booking_request")
