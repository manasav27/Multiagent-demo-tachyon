"""Sequential booking workflow definition."""

from google.adk.workflow import Workflow

from ..agents.multiagents import (
    create_access_agent,
    create_availability_agent,
    create_duration_agent,
    create_reservation_agent,
)
from .booking_nodes import create_booking_route_node


def create_sequential_booking_workflow(model: str) -> Workflow:
    """Run the booking specialists one after another."""
    route_node = create_booking_route_node()
    access_agent = create_access_agent(model)
    availability_agent = create_availability_agent(model)
    duration_agent = create_duration_agent(model)
    reservation_agent = create_reservation_agent(model)

    return Workflow(
        name="booking_workflow_sequential",
        description=(
            "Sequential booking workflow: intake -> access -> availability "
            "-> duration -> reservation."
        ),
        edges=[
            ("START", route_node, {"complete": access_agent}),
            (
                access_agent,
                availability_agent,
                duration_agent,
                reservation_agent,
            ),
        ],
    )


def create_booking_workflow(model: str) -> Workflow:
    """Backward-compatible alias for the sequential workflow."""
    return create_sequential_booking_workflow(model)
