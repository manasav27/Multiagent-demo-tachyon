"""Parallel booking workflow definition."""

from google.adk.workflow import JoinNode, Workflow

from ..agents.multiagents import (
    create_access_agent,
    create_availability_agent,
    create_duration_agent,
    create_reservation_agent,
)
from .booking_nodes import create_booking_route_node


def create_parallel_booking_workflow(model: str) -> Workflow:
    """Run access, availability, and duration checks concurrently, then reserve."""
    route_node = create_booking_route_node()
    access_agent = create_access_agent(model)
    availability_agent = create_availability_agent(model)
    duration_agent = create_duration_agent(model)
    reservation_agent = create_reservation_agent(model)
    validation_join = JoinNode(name="validation_join")

    return Workflow(
        name="booking_workflow_parallel",
        description=(
            "Parallel booking workflow: permission, availability, and duration checks "
            "run concurrently before confirmed reservation."
        ),
        edges=[ # parallel graph is defined here
            (
                "START",
                route_node,
                {"complete": (availability_agent, duration_agent, access_agent)},
            ),
            (
                (access_agent, availability_agent, duration_agent),
                validation_join,
                reservation_agent,
            ),
        ],
    )


def create_parallel_preflight(model: str) -> Workflow:
    """Backward-compatible alias for the parallel workflow."""
    return create_parallel_booking_workflow(model)
