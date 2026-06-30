"""Compatibility aliases for the booking workflows."""

from google.adk.workflow import Workflow

from .parallel_workflow import create_parallel_booking_workflow
from .sequential_workflow import create_sequential_booking_workflow


def create_parallel_management_workflow(model: str) -> Workflow:
    """Return the booking-only parallel workflow."""
    return create_parallel_booking_workflow(model)


def create_sequential_management_workflow(model: str) -> Workflow:
    """Return the booking-only sequential workflow."""
    return create_sequential_booking_workflow(model)
