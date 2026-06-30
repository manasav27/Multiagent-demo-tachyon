"""Print seeded rooms, employees, and persisted reservations for demonstrations."""

from conference_booking_assistant.database.connection import connect


def main() -> None:
    with connect() as connection:
        for table in ("employees", "rooms", "reservations", "audit_log"):
            rows = connection.execute(f"SELECT * FROM {table}").fetchall()
            print(f"\n{table} ({len(rows)})")
            for row in rows:
                print(dict(row))


if __name__ == "__main__":
    main()
