"""Employee and room access verification tool."""

from typing import Any

from ..database.repository import get_employee, get_room
from ..utils.logger import get_logger

logger = get_logger(__name__)


def verify_employee_access(employee_email: str, room_name: str) -> dict[str, Any]:
    """Verify that an active employee has the access level required by a room.

    Args:
        employee_email: Employee's full company email address.
        room_name: Exact or user-provided conference room name.

    Returns:
        A structured access decision with a human-readable reason.
    """
    employee = get_employee(employee_email) #It reads employee and room from database , these db function are in repository.py
    room = get_room(room_name)
    if employee is None:
        return {
            "allowed": False,
            "reason": "Employee was not found.",
            "employee_email": employee_email,
        }
    if not employee["is_active"]:
        return {
            "allowed": False,
            "reason": "Employee account is inactive.",
            "employee_email": employee_email,
        }
    if room is None or not room["is_active"]:
        return {
            "allowed": False,
            "reason": "Room was not found or is inactive.",
            "room_name": room_name,
        }
    allowed = employee["access_level"] >= room["min_access_level"]
    logger.info(
        "Access decision employee=%s room=%s allowed=%s", employee_email, room_name, allowed
    )
    return {
        "allowed": allowed,
        "reason": (
            "Access granted."
            if allowed
            else "Employee access level is too low for this room."
        ),
        "employee_email": employee["email"],
        "employee_name": employee["full_name"],
        "employee_access_level": employee["access_level"],
        "room_name": room["room_name"],
        "required_access_level": room["min_access_level"],
    }
