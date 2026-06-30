"""Reservation persistence and optional database retrieval tools."""

from typing import Any

from ..database.repository import cancel_reservation as cancel_reservation_record
from ..database.repository import cancel_reservations as cancel_reservation_records
from ..database.repository import (
    insert_reservation,
    list_reservations,
    list_rooms,
    parse_iso_datetime,
)


def search_rooms(minimum_capacity: int = 1, required_amenity: str = "") -> dict[str, Any]:
    """Retrieve active conference rooms matching capacity and an optional amenity.

    Args:
        minimum_capacity: Smallest acceptable room capacity.
        required_amenity: Optional amenity phrase such as video conferencing.
    """
    rooms = list_rooms(minimum_capacity, required_amenity)
    return {"count": len(rooms), "rooms": rooms}


def get_reservations(
    employee_email: str = "",
    room_name: str = "",
    status: str = "CONFIRMED",
) -> dict[str, Any]:
    """Retrieve reservations, optionally filtered by employee, room, or status.

    Args:
        employee_email: Optional exact employee email filter.
        room_name: Optional exact conference room filter.
        status: Reservation status to return. Use empty string for all statuses.
    """
    reservations = list_reservations(employee_email, room_name, status)
    return {"count": len(reservations), "reservations": reservations}


def create_reservation( #for 1 single room booking
    employee_email: str,
    room_name: str,
    title: str,
    start_time: str,
    end_time: str,
    duration_minutes: int,
    attendee_count: int,
) -> dict[str, Any]:
    """Persist a confirmed reservation after all preflight checks pass.

    This tool causes a database write and must only be called with the user's
    explicit confirmation. It atomically repeats access, capacity, and conflict checks.

    Args:
        employee_email: Booking employee's company email.
        room_name: Conference room name.
        title: Meeting title.
        start_time: ISO-8601 start date-time.
        end_time: ISO-8601 end date-time.
        duration_minutes: Previously calculated whole-minute duration.
        attendee_count: Number of attendees.
    """
    duration_minutes = _duration_from_times(start_time, end_time)
    return insert_reservation( #through here it enters into repo to insert into database
        employee_email=employee_email,
        room_name=room_name,
        title=title,
        start_time=start_time,
        end_time=end_time,
        duration_minutes=duration_minutes,
        attendee_count=attendee_count,
    )


def _duration_from_times(start_time: str, end_time: str) -> int:
    start = parse_iso_datetime(str(start_time))
    end = parse_iso_datetime(str(end_time))
    seconds = (end - start).total_seconds()
    if seconds <= 0 or seconds % 60:
        raise ValueError("Meeting duration must be positive whole minutes.")
    return int(seconds // 60)


def _with_duration(booking: dict[str, Any]) -> dict[str, Any]:
    return {
        **booking,
        "duration_minutes": _duration_from_times(
            str(booking["start_time"]),
            str(booking["end_time"]),
        ),
    }


def create_reservations(bookings: list[dict[str, Any]]) -> dict[str, Any]:
    """Create up to three reservations from structured LLM-selected bookings.

    Args:
        bookings: Complete booking objects with the same fields as create_reservation.
    """
    if len(bookings) > 3:
        return {
            "status": "rejected",
            "reason": "I can book up to 3 reservations at a time. Please send 1, 2, or 3 bookings.",
            "confirmed_count": 0,
            "failed_count": 0,
            "confirmed": [],
            "failed": [],
        }

    confirmed: list[dict[str, Any]] = []
    failed: list[dict[str, Any]] = []
    for index, booking in enumerate(bookings, start=1): #loops through each booking
        try:
            confirmed.append(create_reservation(**_with_duration(booking))) #calls single booking tool
        except (TypeError, ValueError) as error:
            failed.append({"index": index, "booking": booking, "reason": str(error)})

    return {
        "status": "confirmed" if confirmed and not failed else "partial" if confirmed else "failed",
        "confirmed_count": len(confirmed),
        "failed_count": len(failed),
        "confirmed": confirmed,
        "failed": failed,
    }


def cancel_reservation( #for 1 single room cancellation
    reservation_id: int | None = None,
    employee_email: str = "",
    room_name: str = "",
    title: str = "",
    start_time: str = "",
    end_time: str = "",
    attendee_count: int | None = None,
) -> dict[str, Any]:
    """Cancel a confirmed reservation and preserve the audit trail."""
    has_exact_details = (
        employee_email.strip()
        and room_name.strip()
        and title.strip()
        and start_time.strip()
        and end_time.strip()
        and attendee_count is not None
    )
    if reservation_id is None and not has_exact_details:
        has_partial_details = any(
            (
                employee_email.strip(),
                room_name.strip(),
                title.strip(),
                start_time.strip(),
                end_time.strip(),
                attendee_count is not None,
            )
        )
        if not has_partial_details:
            return {
                "status": "needs_clarification",
                "reason": "Please provide a reservation id, room name, or employee email.",
            }

        matches = list_reservations(employee_email, room_name, "CONFIRMED") # If partial details exist, it searches reservations
        if title.strip():
            matches = [item for item in matches if item["title"] == title.strip()]
        if start_time.strip():
            matches = [item for item in matches if item["start_time"] == start_time]
        if end_time.strip():
            matches = [item for item in matches if item["end_time"] == end_time]
        if attendee_count is not None:
            matches = [item for item in matches if item["attendee_count"] == attendee_count]

        if len(matches) == 1: #f exactly one matching reservation is found, it cancels it automatically.
            return cancel_reservation_record(reservation_id=matches[0]["reservation_id"])
        if matches: # If multiple matching reservations are found, it asks the user which reservation should be cancelled.
            return {
                "status": "needs_clarification",
                "reason": (
                    "Multiple confirmed reservations match. "
                    "Please provide the reservation id."
                ),
                "count": len(matches),
                "reservations": matches,
            }
        return {
            "status": "not_found",
            "reason": "No confirmed reservation matched those details.",
        }

    return cancel_reservation_record( #It jumps to repository here:
        reservation_id=reservation_id,
        employee_email=employee_email,
        room_name=room_name,
        title=title,
        start_time=start_time,
        end_time=end_time,
        attendee_count=attendee_count,
    )


def cancel_reservations(
    reservation_ids: list[int] | None = None,
    room_names: list[str] | None = None,
    employee_email: str = "",
) -> dict[str, Any]:
    """Cancel multiple confirmed reservations from structured LLM-selected values.

    Args:
        reservation_ids: Reservation ids to cancel.
        room_names: Room names whose confirmed reservations should be cancelled.
        employee_email: Optional employee filter for room-based cancellation.
    """
    if not reservation_ids and not room_names:
        return {
            "status": "needs_clarification",
            "reason": "Please provide reservation ids or room names to cancel.",
            "cancelled_count": 0,
            "cancelled": [],
        }
    return cancel_reservation_records(
        reservation_ids=reservation_ids,
        room_names=room_names,
        employee_email=employee_email,
    )
