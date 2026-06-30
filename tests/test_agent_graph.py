from google.adk.agents import LlmAgent
from google.adk.workflow import FunctionNode, Workflow
from google.genai import types

from conference_booking_assistant.agents.multiagents import (
    create_access_agent,
    create_availability_agent,
    create_duration_agent,
    create_reservation_agent,
)
from conference_booking_assistant.agents.multiagents.reservation_agent import (
    mark_booking_request_complete,
)
from conference_booking_assistant.agents.prompts import (
    ACCESS_INSTRUCTION,
    AVAILABILITY_INSTRUCTION,
    DURATION_INSTRUCTION,
    RESERVATION_INSTRUCTION,
)
from conference_booking_assistant.workflows.booking_nodes import (
    create_booking_route_node,
    route_booking_request,
)
from conference_booking_assistant.workflows.management_workflow import (
    create_parallel_management_workflow,
    create_sequential_management_workflow,
)
from conference_booking_assistant.workflows.parallel_workflow import (
    create_parallel_booking_workflow,
)
from conference_booking_assistant.workflows.sequential_workflow import (
    create_sequential_booking_workflow,
)


def test_booking_and_cancel_agents_are_llm_agents():
    for factory in (
        create_access_agent,
        create_availability_agent,
        create_duration_agent,
        create_reservation_agent,
    ):
        agent = factory("gemini-2.5-flash")
        assert isinstance(agent, LlmAgent)


def test_booking_route_node_is_a_function_node():
    assert isinstance(create_booking_route_node(), FunctionNode)


class _FakeRouteContext:
    def __init__(self, text: str):
        self.user_content = types.Content(role="user", parts=[types.Part(text=text)])
        self.state = {}


def test_booking_route_node_forwards_original_user_text():
    ctx = _FakeRouteContext("Book Orchid for alice@company.com tomorrow.")

    event = route_booking_request(ctx, node_input={"route": "complete"})

    assert event.output == "Book Orchid for alice@company.com tomorrow."
    assert event.actions.route == "complete"
    assert ctx.state["booking_request_text"] == event.output
    assert ctx.state["latest_user_request_text"] == "Book Orchid for alice@company.com tomorrow."
    assert ctx.state["access_result"] == {}
    assert ctx.state["availability_result"] == {}
    assert ctx.state["duration_result"] == {}
    assert ctx.state["reservation_result"] == {}


def test_booking_route_node_accumulates_partial_turns():
    ctx = _FakeRouteContext("on July 11, 2026")
    ctx.state["booking_request_text"] = "Book Orchid for alice@company.com"

    event = route_booking_request(ctx, node_input=None)

    assert event.output == "on July 11, 2026"
    assert ctx.state["booking_request_text"] == (
        "Book Orchid for alice@company.com\non July 11, 2026"
    )
    assert ctx.state["latest_user_request_text"] == "on July 11, 2026"
    assert event.actions.route == "complete"


def test_booking_route_node_starts_fresh_after_completed_request():
    ctx = _FakeRouteContext("Book Lotus for alice@company.com tomorrow.")
    ctx.state["booking_request_text"] = "Book Lotus for bob@company.com yesterday."
    ctx.state["booking_request_complete"] = True
    ctx.state["access_result"] = {"allowed": True}
    ctx.state["availability_result"] = {"available": True}
    ctx.state["duration_result"] = {"valid": True}
    ctx.state["reservation_result"] = {"reservation_id": 12, "status": "confirmed"}

    event = route_booking_request(ctx, node_input=None)

    assert event.output == "Book Lotus for alice@company.com tomorrow."
    assert ctx.state["booking_request_text"] == event.output
    assert ctx.state["booking_request_complete"] is False
    assert ctx.state["access_result"] == {}
    assert ctx.state["availability_result"] == {}
    assert ctx.state["duration_result"] == {}
    assert ctx.state["reservation_result"] == {"reservation_id": 12, "status": "confirmed"}
    assert event.actions.route == "complete"


def test_booking_route_node_outputs_latest_even_with_unrelated_history():
    ctx = _FakeRouteContext("Book Sapphire for elaine@company.com tomorrow.")
    ctx.state["booking_request_text"] = "how to make salad"

    event = route_booking_request(ctx, node_input=None)

    assert event.output == "Book Sapphire for elaine@company.com tomorrow."
    assert ctx.state["booking_request_text"] == (
        "how to make salad\nBook Sapphire for elaine@company.com tomorrow."
    )


class _FakeToolContext:
    def __init__(self):
        self.state = {}


def test_reservation_tool_callback_marks_completed_requests():
    ctx = _FakeToolContext()

    mark_booking_request_complete(None, {}, ctx, {"status": "confirmed"})

    assert ctx.state["booking_request_complete"] is True


def test_workflows_build_with_four_specialist_agents():
    for factory in (
        create_sequential_booking_workflow,
        create_parallel_booking_workflow,
        create_sequential_management_workflow,
        create_parallel_management_workflow,
    ):
        workflow = factory("gemini-2.5-flash")
        assert isinstance(workflow, Workflow)
        node_names = {node.name for node in workflow.graph.nodes}
        llm_node_names = {
            node.name for node in workflow.graph.nodes if isinstance(node, LlmAgent)
        }
        assert llm_node_names == {
            "access_checker",
            "availability_checker",
            "duration_calculator",
            "reservation_creator",
        }
        assert "route_booking_request" in node_names
        assert "request_intake" not in node_names
        assert "booking_clarifier" not in node_names
        assert "route_user_intent" not in node_names
        assert "cancellation_intake" not in node_names


def test_availability_agent_has_room_search_tool():
    agent = create_availability_agent("gemini-2.5-flash")
    tool_names = [getattr(tool, "__name__", getattr(tool, "name", "")) for tool in agent.tools]

    assert "check_room_availability" in tool_names
    assert "search_rooms" in tool_names


def test_prompts_require_missing_title_and_scope_boundary():
    assert "Meeting title is required." in RESERVATION_INSTRUCTION
    assert "Never invent or rename the meeting yourself." in RESERVATION_INSTRUCTION
    assert "do not have general knowledge for that request" in AVAILABILITY_INSTRUCTION
    assert "even if the meeting title contains business words" in AVAILABILITY_INSTRUCTION
    assert "Latest user request is authoritative" in AVAILABILITY_INSTRUCTION


def test_specialist_prompts_cover_multi_booking_checks():
    assert "For 2 or 3 booking requests, call verify_employee_access once per booking" in (
        ACCESS_INSTRUCTION
    )
    assert "Return the complete tool result for each checked booking" in ACCESS_INSTRUCTION
    assert "For 2 or 3 booking requests, call check_room_availability once per booking" in (
        AVAILABILITY_INSTRUCTION
    )
    assert "Return the complete tool result for each checked booking" in (
        AVAILABILITY_INSTRUCTION
    )
    assert "For 2 or 3 booking requests, call calculate_meeting_duration once per booking" in (
        DURATION_INSTRUCTION
    )
    assert "Return the complete tool result for each checked booking" in DURATION_INSTRUCTION


def test_reservation_agent_has_cancellation_tools():
    agent = create_reservation_agent("gemini-2.5-flash")
    tool_names = [getattr(tool, "__name__", getattr(tool, "name", "")) for tool in agent.tools]

    assert "create_reservation" in tool_names
    assert "create_reservations" in tool_names
    assert "cancel_reservation" in tool_names
    assert "cancel_reservations" in tool_names
    assert "get_reservations" in tool_names


def test_reservation_prompt_covers_cancellation_paths():
    assert "First decide whether the Latest user request is asking to cancel" in (
        RESERVATION_INSTRUCTION
    )
    assert "If exactly one matching confirmed reservation is identified" in (
        RESERVATION_INSTRUCTION
    )
    assert "Do not ask booking-creation questions on a cancellation turn." in (
        RESERVATION_INSTRUCTION
    )
    assert "multiple reservation ids or room names" in RESERVATION_INSTRUCTION
    assert "cancel_reservations once" in RESERVATION_INSTRUCTION
    assert "For room/email-only cancellation, call get_reservations first" in (
        RESERVATION_INSTRUCTION
    )
    assert "If the request contains more than 3 booking requests" in RESERVATION_INSTRUCTION
    assert "If the request contains 2 or 3 complete booking requests" in RESERVATION_INSTRUCTION
    assert "continuing an incomplete multi-booking request" in RESERVATION_INSTRUCTION
    assert "duration_minutes may be included" in RESERVATION_INSTRUCTION
    assert "For vague follow-ups such as" in RESERVATION_INSTRUCTION
    assert "Never cancel reservations from availability_result.conflicts" in (
        RESERVATION_INSTRUCTION
    )
    assert "were actually confirmed" in RESERVATION_INSTRUCTION
    assert "still call create_reservations once even" in RESERVATION_INSTRUCTION
    assert "Do not block every booking because one item failed" in (
        RESERVATION_INSTRUCTION
    )
