"""Room availability specialist agent."""

from google.adk.agents import LlmAgent

from ...tools import check_room_availability, search_rooms
from ..prompts import AVAILABILITY_INSTRUCTION


def create_availability_agent(model: str) -> LlmAgent:
    """Create the specialist that checks room capacity and scheduling conflicts."""
    return LlmAgent(
        name="availability_checker",
        model=model,
        instruction=AVAILABILITY_INSTRUCTION,
        tools=[check_room_availability, search_rooms],
        output_key="availability_result",
        mode="single_turn",
    )
