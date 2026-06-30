"""Meeting-duration specialist agent."""

from google.adk.agents import LlmAgent

from ...tools import calculate_meeting_duration
from ..prompts import DURATION_INSTRUCTION


def create_duration_agent(model: str) -> LlmAgent:
    """Create the specialist that invokes deterministic duration computation."""
    return LlmAgent(
        name="duration_calculator",
        model=model,
        instruction=DURATION_INSTRUCTION,
        tools=[calculate_meeting_duration],
        output_key="duration_result",
        mode="single_turn",
    )
