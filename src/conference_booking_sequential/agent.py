"""ADK discovery module for the sequential booking flow."""

import sys
from pathlib import Path

PACKAGE_ROOT = Path(__file__).resolve().parent
if str(PACKAGE_ROOT) not in sys.path:
    sys.path.insert(0, str(PACKAGE_ROOT))

from conference_booking_assistant.workflows.root_agent import (  # noqa: E402
    build_app,
    build_sequential_app_root_agent,
)

root_agent = build_sequential_app_root_agent()
app = build_app("conference_booking_sequential", root_agent)

__all__ = ["app", "root_agent"]
