"""Conference booking data access and transactional persistence."""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any

from ..config.settings import get_settings
from .connection import connect

_INITIALIZED_DATABASES: set[str] = set()


def _database_key(database_path: Path | str | None = None) -> str:
    settings = get_settings()
    if database_path is not None:
        return f"sqlite:{Path(database_path).resolve()}"
    if settings.database_backend == "mysql":
        return f"mysql:{settings.cloud_sql_connection_name}:{settings.mysql_database}"
    return f"sqlite:{settings.database_path.resolve()}"


def initialize_database(database_path: Path | str | None = None) -> None:
    """Create tables and idempotently seed demonstration data."""
    key = _database_key(database_path)
    schema_name = (
        "schema.sql"
        if database_path is not None or get_settings().database_backend == "sqlite"
        else "schema_mysql.sql"
    )
    schema = Path(__file__).with_name(schema_name).read_text(encoding="utf-8")
    with connect(database_path) as connection:
        connection.executescript(schema)
    _INITIALIZED_DATABASES.add(key)


def _ensure_database(database_path: Path | str | None = None) -> None:
    key = _database_key(database_path)
    if key not in _INITIALIZED_DATABASES:
        initialize_database(database_path)


def _room_name_candidates(room_name: str) -> list[str]:
    raw_name = room_name.strip()
    if not raw_name:
        return []
    candidates = [raw_name]
    lower_name = raw_name.casefold()
    for suffix in (" conference room", " meeting room", " room"):
        if lower_name.endswith(suffix):
            without_suffix = raw_name[: -len(suffix)].strip()
            if without_suffix:
                candidates.append(without_suffix)
    unique_candidates: list[str] = []
    seen: set[str] = set()
    for candidate in candidates:
        key = candidate.casefold()
        if key not in seen:
            seen.add(key)
            unique_candidates.append(candidate)
    return unique_candidates


def get_employee(email: str, database_path: Path | str | None = None) -> dict[str, Any] | None:
    _ensure_database(database_path)
    with connect(database_path) as connection:
        row = connection.execute(
            "SELECT * FROM employees WHERE email = ? COLLATE NOCASE", (email.strip(),)
        ).fetchone()
    return dict(row) if row else None


def get_room(room_name: str, database_path: Path | str | None = None) -> dict[str, Any] | None:
    _ensure_database(database_path)
    with connect(database_path) as connection:
        row = None
        for candidate in _room_name_candidates(room_name):
            row = connection.execute(
                "SELECT * FROM rooms WHERE room_name = ? COLLATE NOCASE", (candidate,)
            ).fetchone()
            if row:
                break
    return dict(row) if row else None


def list_rooms(
    minimum_capacity: int = 1,
    required_amenity: str = "",
    database_path: Path | str | None = None,
) -> list[dict[str, Any]]:
    _ensure_database(database_path)
    query = """
        SELECT room_name, location, capacity, min_access_level, amenities
        FROM rooms
        WHERE is_active = 1 AND capacity >= ?
    """
    parameters: list[Any] = [minimum_capacity]
    if required_amenity.strip():
        query += " AND amenities LIKE ?"
        parameters.append(f"%{required_amenity.strip()}%")
    query += " ORDER BY capacity, room_name"
    with connect(database_path) as connection:
        rows = connection.execute(query, parameters).fetchall()
    return [dict(row) for row in rows]


def find_conflicts(
    room_id: int,
    start_time: str,
    end_time: str,
    database_path: Path | str | None = None,
) -> list[dict[str, Any]]:
    _ensure_database(database_path)
    with connect(database_path) as connection:
        rows = connection.execute(
            """
            SELECT reservation_id, title, start_time, end_time
            FROM reservations
            WHERE room_id = ? AND status = 'CONFIRMED'
              AND start_time < ? AND end_time > ?
            ORDER BY start_time
            """,
            (room_id, end_time, start_time),
        ).fetchall()
    return [dict(row) for row in rows]


def insert_reservation( #Actual DB insert happens in insert_reservation.
    *,
    employee_email: str,
    room_name: str,
    title: str,
    start_time: str,
    end_time: str,
    duration_minutes: int,
    attendee_count: int,
    database_path: Path | str | None = None,
) -> dict[str, Any]:
    """Atomically revalidate and persist a booking."""
    _ensure_database(database_path)
    connection = connect(database_path)
    try:
        connection.execute("BEGIN IMMEDIATE")
        employee = connection.execute(
            "SELECT * FROM employees WHERE email = ? COLLATE NOCASE", (employee_email.strip(),)
        ).fetchone()
        room = connection.execute(
            "SELECT * FROM rooms WHERE room_name = ? COLLATE NOCASE", (room_name.strip(),)
        ).fetchone()
        if not employee or not employee["is_active"]:
            raise ValueError("Employee is unknown or inactive.")
        if not room or not room["is_active"]:
            raise ValueError("Room is unknown or inactive.")
        if employee["access_level"] < room["min_access_level"]:
            raise ValueError("Employee does not have access to this room.")
        if attendee_count > room["capacity"]:
            raise ValueError("Room capacity is insufficient.")
        existing = connection.execute( #It checks duplicate same reservation:
            """
            SELECT reservation_id, title, start_time, end_time, duration_minutes,
                   attendee_count, status
            FROM reservations
            WHERE employee_id = ? AND room_id = ? AND status = 'CONFIRMED'
              AND title = ? AND start_time = ? AND end_time = ?
              AND attendee_count = ?
            LIMIT 1
            """,
            (
                employee["employee_id"],
                room["room_id"],
                title.strip(),
                start_time,
                end_time,
                attendee_count,
            ),
        ).fetchone()
        if existing:
            connection.commit()
            return {
                "status": "confirmed",
                "reservation_id": existing["reservation_id"],
                "employee_email": employee["email"],
                "room_name": room["room_name"],
                "title": existing["title"],
                "start_time": existing["start_time"],
                "end_time": existing["end_time"],
                "duration_minutes": existing["duration_minutes"],
                "attendee_count": existing["attendee_count"],
                "already_existed": True,
            }
        conflict = connection.execute( # It checks room conflict again:
            """
            SELECT reservation_id FROM reservations
            WHERE room_id = ? AND status = 'CONFIRMED'
              AND start_time < ? AND end_time > ? LIMIT 1
            """,
            (room["room_id"], end_time, start_time),
        ).fetchone()
        if conflict:
            raise ValueError("Room became unavailable before confirmation.")
        cursor = connection.execute( # Then inserts reservation
            """
            INSERT INTO reservations
              (employee_id, room_id, title, start_time, end_time, duration_minutes, attendee_count)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                employee["employee_id"], room["room_id"], title.strip(), start_time,
                end_time, duration_minutes, attendee_count,
            ),
        )
        reservation_id = cursor.lastrowid
        details = json.dumps({
            "reservation_id": reservation_id,
            "title": title,
            "start_time": start_time,
            "end_time": end_time,
        })
        connection.execute(
            """
            INSERT INTO audit_log (action, employee_email, room_name, details)
            VALUES (?, ?, ?, ?)
            """,
            ("CREATE_RESERVATION", employee_email, room_name, details),
        )
        connection.commit()
        return {
            "status": "confirmed",
            "reservation_id": reservation_id,
            "employee_email": employee["email"],
            "room_name": room["room_name"],
            "title": title,
            "start_time": start_time,
            "end_time": end_time,
            "duration_minutes": duration_minutes,
            "attendee_count": attendee_count,
        }
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def cancel_reservation(
    *,
    reservation_id: int | None = None,
    employee_email: str = "",
    room_name: str = "",
    title: str = "",
    start_time: str = "",
    end_time: str = "",
    attendee_count: int | None = None,
    database_path: Path | str | None = None,
) -> dict[str, Any]:
    """Cancel a confirmed reservation without removing its audit trail."""
    _ensure_database(database_path)
    connection = connect(database_path)
    try:
        connection.execute("BEGIN IMMEDIATE")
        reservation = None
        if reservation_id is not None:
            room_candidates = _room_name_candidates(room_name)
            placeholders = ",".join("?" for _ in room_candidates)
            reservation = connection.execute(
                """
                SELECT r.reservation_id, e.email AS employee_email, rm.room_name,
                       r.title, r.start_time, r.end_time, r.duration_minutes,
                       r.attendee_count
                FROM reservations r
                JOIN employees e ON e.employee_id = r.employee_id
                JOIN rooms rm ON rm.room_id = r.room_id
                WHERE r.reservation_id = ? AND r.status = 'CONFIRMED'
                LIMIT 1
                """,
                (reservation_id,),
            ).fetchone()
        else:
            if (
                not employee_email.strip()
                or not room_name.strip()
                or not title.strip()
                or not start_time.strip()
                or not end_time.strip()
                or attendee_count is None
            ):
                raise ValueError("Reservation details are incomplete.")
            reservation = connection.execute(
                """
                SELECT r.reservation_id, e.email AS employee_email, rm.room_name,
                       r.title, r.start_time, r.end_time, r.duration_minutes,
                       r.attendee_count
                FROM reservations r
                JOIN employees e ON e.employee_id = r.employee_id
                JOIN rooms rm ON rm.room_id = r.room_id
                WHERE e.email = ? COLLATE NOCASE
                  AND rm.room_name COLLATE NOCASE IN ({placeholders})
                  AND r.status = 'CONFIRMED'
                  AND r.title = ?
                  AND r.start_time = ?
                  AND r.end_time = ?
                  AND r.attendee_count = ?
                LIMIT 1
                """.format(placeholders=placeholders),
                (
                    employee_email.strip(),
                    *room_candidates,
                    title.strip(),
                    start_time,
                    end_time,
                    attendee_count,
                ),
            ).fetchone()
        if not reservation:
            raise ValueError("Reservation was not found or is already cancelled.")
        connection.execute(
            "UPDATE reservations SET status = 'CANCELLED' WHERE reservation_id = ?",
            (reservation["reservation_id"],),
        )
        details = json.dumps(
            {
                "reservation_id": reservation["reservation_id"],
                "title": reservation["title"],
                "start_time": reservation["start_time"],
                "end_time": reservation["end_time"],
            }
        )
        connection.execute(
            """
            INSERT INTO audit_log (action, employee_email, room_name, details)
            VALUES (?, ?, ?, ?)
            """,
            (
                "CANCEL_RESERVATION",
                reservation["employee_email"],
                reservation["room_name"],
                details,
            ),
        )
        connection.commit()
        return {
            "status": "cancelled",
            "reservation_id": reservation["reservation_id"],
            "employee_email": reservation["employee_email"],
            "room_name": reservation["room_name"],
            "title": reservation["title"],
            "start_time": reservation["start_time"],
            "end_time": reservation["end_time"],
            "duration_minutes": reservation["duration_minutes"],
            "attendee_count": reservation["attendee_count"],
        }
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def cancel_reservations(
    *,
    reservation_ids: list[int] | None = None,
    room_names: list[str] | None = None,
    employee_email: str = "",
    database_path: Path | str | None = None,
) -> dict[str, Any]:
    """Cancel multiple confirmed reservations by structured identifiers."""
    _ensure_database(database_path)
    ids = sorted({int(value) for value in reservation_ids or [] if int(value) > 0})
    rooms = sorted({value.strip() for value in room_names or [] if value.strip()})
    room_candidates_by_request = {
        room: _room_name_candidates(room)
        for room in rooms
    }
    room_candidates = sorted(
        {
            candidate
            for candidates in room_candidates_by_request.values()
            for candidate in candidates
        },
        key=str.casefold,
    )
    if not ids and not room_candidates:
        raise ValueError("At least one reservation id or room name is required.")

    connection = connect(database_path)
    try:
        connection.execute("BEGIN IMMEDIATE")
        selected: dict[int, Any] = {}
        if ids:
            placeholders = ",".join("?" for _ in ids)
            rows = connection.execute(
                f"""
                SELECT r.reservation_id, e.email AS employee_email, rm.room_name,
                       r.title, r.start_time, r.end_time, r.duration_minutes,
                       r.attendee_count
                FROM reservations r
                JOIN employees e ON e.employee_id = r.employee_id
                JOIN rooms rm ON rm.room_id = r.room_id
                WHERE r.status = 'CONFIRMED' AND r.reservation_id IN ({placeholders})
                """,
                ids,
            ).fetchall()
            selected.update({row["reservation_id"]: row for row in rows})
        if room_candidates:
            placeholders = ",".join("?" for _ in room_candidates)
            parameters: list[Any] = list(room_candidates)
            employee_filter = ""
            if employee_email.strip():
                employee_filter = "AND e.email = ? COLLATE NOCASE"
                parameters.append(employee_email.strip())
            rows = connection.execute(
                f"""
                SELECT r.reservation_id, e.email AS employee_email, rm.room_name,
                       r.title, r.start_time, r.end_time, r.duration_minutes,
                       r.attendee_count
                FROM reservations r
                JOIN employees e ON e.employee_id = r.employee_id
                JOIN rooms rm ON rm.room_id = r.room_id
                WHERE r.status = 'CONFIRMED'
                  AND rm.room_name COLLATE NOCASE IN ({placeholders})
                  {employee_filter}
                ORDER BY rm.room_name, r.start_time
                """,
                parameters,
            ).fetchall()
            selected.update({row["reservation_id"]: row for row in rows})

        cancelled = [dict(row) for row in selected.values()]
        for reservation in cancelled:
            connection.execute(
                "UPDATE reservations SET status = 'CANCELLED' WHERE reservation_id = ?",
                (reservation["reservation_id"],),
            )
            details = json.dumps(
                {
                    "reservation_id": reservation["reservation_id"],
                    "title": reservation["title"],
                    "start_time": reservation["start_time"],
                    "end_time": reservation["end_time"],
                }
            )
            connection.execute(
                """
                INSERT INTO audit_log (action, employee_email, room_name, details)
                VALUES (?, ?, ?, ?)
                """,
                (
                    "CANCEL_RESERVATION",
                    reservation["employee_email"],
                    reservation["room_name"],
                    details,
                ),
            )

        connection.commit()
        cancelled_ids = {reservation["reservation_id"] for reservation in cancelled}
        cancelled_rooms = {reservation["room_name"].casefold() for reservation in cancelled}
        return {
            "status": "cancelled" if cancelled else "not_found",
            "cancelled_count": len(cancelled),
            "cancelled": cancelled,
            "not_found_reservation_ids": [
                reservation_id for reservation_id in ids if reservation_id not in cancelled_ids
            ],
            "not_found_room_names": [
                room_name
                for room_name in rooms
                if not any(
                    candidate.casefold() in cancelled_rooms
                    for candidate in room_candidates_by_request[room_name]
                )
            ],
        }
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def list_reservations(
    employee_email: str = "",
    room_name: str = "",
    status: str = "CONFIRMED",
    database_path: Path | str | None = None,
) -> list[dict[str, Any]]:
    _ensure_database(database_path)
    query = """
        SELECT r.reservation_id, e.email AS employee_email, e.full_name AS employee_name,
               rm.room_name,
               r.title, r.start_time, r.end_time, r.duration_minutes,
               r.attendee_count, r.status, r.created_at
        FROM reservations r
        JOIN employees e ON e.employee_id = r.employee_id
        JOIN rooms rm ON rm.room_id = r.room_id
        WHERE 1 = 1
    """
    parameters: list[str] = []
    if employee_email.strip():
        query += " AND e.email = ? COLLATE NOCASE"
        parameters.append(employee_email.strip())
    if room_name.strip():
        room_candidates = _room_name_candidates(room_name)
        placeholders = ",".join("?" for _ in room_candidates)
        query += f" AND rm.room_name COLLATE NOCASE IN ({placeholders})"
        parameters.extend(room_candidates)
    if status.strip():
        query += " AND r.status = ?"
        parameters.append(status.strip().upper())
    query += " ORDER BY r.start_time"
    with connect(database_path) as connection:
        rows = connection.execute(query, parameters).fetchall()
    return [dict(row) for row in rows]


def exact_reservation_exists(
    *,
    employee_email: str,
    room_name: str,
    title: str,
    start_time: str,
    end_time: str,
    duration_minutes: int,
    attendee_count: int,
    database_path: Path | str | None = None,
) -> bool:
    """Return whether the exact confirmed reservation already exists."""
    _ensure_database(database_path)
    with connect(database_path) as connection:
        row = connection.execute(
            """
            SELECT 1
            FROM reservations r
            JOIN employees e ON e.employee_id = r.employee_id
            JOIN rooms rm ON rm.room_id = r.room_id
            WHERE e.email = ? COLLATE NOCASE
              AND rm.room_name = ? COLLATE NOCASE
              AND r.status = 'CONFIRMED'
              AND r.title = ?
              AND r.start_time = ?
              AND r.end_time = ?
              AND r.duration_minutes = ?
              AND r.attendee_count = ?
            LIMIT 1
            """,
            (
                employee_email.strip(), room_name.strip(), title.strip(), start_time,
                end_time, duration_minutes, attendee_count,
            ),
        ).fetchone()
    return row is not None


def parse_iso_datetime(value: str) -> datetime:
    """Parse an ISO-8601 date-time and reject date-only values."""
    parsed = datetime.fromisoformat(value)
    if "T" not in value and " " not in value:
        raise ValueError("A time is required, not only a date.")
    return parsed
