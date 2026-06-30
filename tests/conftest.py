from __future__ import annotations

from pathlib import Path

import pytest

from conference_booking_assistant.database.repository import initialize_database


@pytest.fixture
def database_path(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    path = tmp_path / "test_booking.db"
    monkeypatch.setenv("DATABASE_BACKEND", "sqlite")
    monkeypatch.setenv("DATABASE_PATH", str(path))
    initialize_database(path)
    return path
