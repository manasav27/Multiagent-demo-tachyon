"""Top-level ADK application builders."""

from google.adk.apps import App, ResumabilityConfig

from ..config.settings import get_settings
from .parallel_workflow import create_parallel_booking_workflow
from .sequential_workflow import create_sequential_booking_workflow


def build_parallel_root_agent():
    """Build the ADK root workflow for the parallel demo app."""
    model = get_settings().agent_model
    return create_parallel_booking_workflow(model)


def build_sequential_root_agent():
    """Build the ADK root workflow for the sequential demo app."""
    model = get_settings().agent_model
    return create_sequential_booking_workflow(model)


def build_parallel_app_root_agent():
    """Build the ADK root workflow used by the parallel app."""
    model = get_settings().agent_model
    return create_parallel_booking_workflow(model)


def build_sequential_app_root_agent():
    """Build the ADK root workflow used by the sequential app."""
    model = get_settings().agent_model
    return create_sequential_booking_workflow(model)


def build_app(name: str, root_agent): #Both workflows call the same function to create the ADK application.
    """Build a named ADK app around a root workflow."""
    return App( #creates adk app 
        name=name,
        root_agent=root_agent,
        resumability_config=ResumabilityConfig(is_resumable=True), #is_resumable=True is why half/continued conversations can remember previous state.
    )
