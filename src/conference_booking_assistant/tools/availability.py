"""Room availability and capacity tool."""

from typing import Any

from ..database.repository import find_conflicts, get_room, list_rooms, parse_iso_datetime


def _alternative_rooms(
    *,
    excluded_room_name: str,
    attendee_count: int,
    start_time: str,
    end_time: str,
) -> list[dict[str, Any]]:
    """Return active same-time alternatives that satisfy the attendee count."""
    alternatives: list[dict[str, Any]] = []
    for room in list_rooms(minimum_capacity=attendee_count):
        if room["room_name"].casefold() == excluded_room_name.casefold():
            continue
        room_details = get_room(room["room_name"])
        if room_details is None:
            continue
        if find_conflicts(room_details["room_id"], start_time, end_time):
            continue
        alternatives.append(
            {
                "room_name": room["room_name"],
                "location": room["location"],
                "capacity": room["capacity"],
            }
        )
    return alternatives


def check_room_availability(
    room_name: str,
    start_time: str,
    end_time: str,
    attendee_count: int,
    title: str = "",
) -> dict[str, Any]:
    """Check room existence, capacity, time validity, and reservation conflicts.

    Args:
        room_name: Conference room name.
        start_time: ISO-8601 local start date-time, for example 2026-07-10T10:00:00+05:30.
        end_time: ISO-8601 local end date-time in the same timezone as start_time.
        attendee_count: Number of meeting attendees.
        title: Optional meeting title to carry forward to the reservation step.

    Returns:
        A structured availability decision and any conflicting reservations.
    """
    room = get_room(room_name) #gets room from database, these db function are in repository.py
    if attendee_count < 1:
        return {"available": False, "reason": "Attendee count must be positive."}
    if room is None or not room["is_active"]:
        alternative_rooms = _alternative_rooms(
            excluded_room_name=room_name,
            attendee_count=attendee_count,
            start_time=start_time,
            end_time=end_time,
        )
        return {
            "available": False,
            "reason": "Room was not found or is inactive.",
            "alternative_rooms": alternative_rooms,
        }
    if attendee_count > room["capacity"]:
        return {
            "available": False,
            "reason": f"Room capacity is {room['capacity']}, below {attendee_count} attendees.",
            "capacity": room["capacity"],
            "alternative_rooms": _alternative_rooms(
                excluded_room_name=room["room_name"],
                attendee_count=attendee_count,
                start_time=start_time,
                end_time=end_time,
            ),
        }
    try:
        start = parse_iso_datetime(start_time)
        end = parse_iso_datetime(end_time)
    except ValueError as error:
        return {"available": False, "reason": f"Invalid date-time: {error}"}
    if end <= start:
        return {"available": False, "reason": "End time must be after start time."}
    conflicts = find_conflicts(room["room_id"], start.isoformat(), end.isoformat()) #overlapping conflicts are checked here
    alternative_rooms = (
        _alternative_rooms(
            excluded_room_name=room["room_name"],
            attendee_count=attendee_count,
            start_time=start.isoformat(),
            end_time=end.isoformat(),
        )
        if conflicts
        else []
    )
    return {
        "available": not conflicts,
        "reason": "Room is available." if not conflicts else "Room has an overlapping reservation.",
        "room_name": room["room_name"],
        "location": room["location"],
        "capacity": room["capacity"],
        "start_time": start.isoformat(),
        "end_time": end.isoformat(),
        "attendee_count": attendee_count,
        "title": title.strip(),
        "conflicts": conflicts,
        "alternative_rooms": alternative_rooms,
    }
