"""Employee room-access specialist agent."""

from google.adk.agents import LlmAgent

from ...tools import verify_employee_access
from ..prompts import ACCESS_INSTRUCTION


def create_access_agent(model: str) -> LlmAgent: #agent is created here
    """Create the specialist that invokes the employee-access tool."""
    return LlmAgent(
        name="access_checker",
        model=model,
        instruction=ACCESS_INSTRUCTION,
        tools=[verify_employee_access], #tools are passed here
        output_key="access_result", #output goes here
        mode="single_turn",
    )
