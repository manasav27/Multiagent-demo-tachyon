"""Deploy through ADK's supported Agent Engine CLI using environment settings."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
ADK = Path(sys.executable).with_name("adk.exe" if os.name == "nt" else "adk")

APPS = {
    "parallel": (
        "Conference Booking Assistant - Parallel",
        "src/conference_booking_parallel",
    ),
    "sequential": (
        "Conference Booking Assistant - Sequential",
        "src/conference_booking_sequential",
    ),
}

DEPLOY_ENV_ALLOWLIST = {
    "AGENT_MODEL",
    "APP_TIMEZONE",
    "CLOUD_SQL_CONNECTION_NAME",
    "DATABASE_BACKEND",
    "GOOGLE_CLOUD_LOCATION",
    "GOOGLE_CLOUD_PROJECT",
    "GOOGLE_GENAI_USE_VERTEXAI",
    "LOG_LEVEL",
    "MYSQL_DATABASE",
    "MYSQL_PASSWORD",
    "MYSQL_USER",
}


def _sanitized_env_file() -> Path:
    """Create an env file for Agent Runtime without blank values."""
    source = ROOT / ".env"
    target = Path(tempfile.mkdtemp(prefix="agent_engine_env_")) / ".env"
    lines: list[str] = []
    for line in source.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or "=" not in stripped:
            continue
        name, value = stripped.split("=", 1)
        name = name.strip()
        if name in DEPLOY_ENV_ALLOWLIST and value.strip():
            lines.append(f"{name}={value.strip()}")
    target.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return target


def _stage_app(app_name: str, app_path: str, stage_root: Path) -> Path:
    """Create a deployable app folder containing the shared assistant package."""
    source_app = ROOT / app_path
    staged_app = stage_root / source_app.name
    ignore = shutil.ignore_patterns(".adk", "__pycache__", "*.pyc")
    shutil.copytree(source_app, staged_app, ignore=ignore)
    shutil.copytree(
        ROOT / "src" / "conference_booking_assistant",
        staged_app / "conference_booking_assistant",
        ignore=ignore,
    )
    print(f"Prepared staged deploy folder for {app_name}: {staged_app}")
    return staged_app


def main() -> None:
    load_dotenv(ROOT / ".env")
    if not ADK.exists():
        raise SystemExit(f"ADK executable not found in current uv environment: {ADK}")
    project = os.getenv("GOOGLE_CLOUD_PROJECT")
    region = os.getenv("GOOGLE_CLOUD_LOCATION", "us-central1")
    if not project or project == "your-gcp-project-id":
        raise SystemExit("Set GOOGLE_CLOUD_PROJECT in .env before deployment.")

    selected = [
        value.strip().casefold()
        for value in os.getenv("DEPLOY_APPS", "parallel,sequential").split(",")
        if value.strip()
    ]
    unknown = sorted(set(selected) - set(APPS))
    if unknown:
        raise SystemExit(f"Unknown DEPLOY_APPS value(s): {', '.join(unknown)}")

    env_file = _sanitized_env_file()
    for app_name in selected:
        display_name, app_path = APPS[app_name]
        with tempfile.TemporaryDirectory(prefix=f"agent_engine_{app_name}_") as temp_dir:
            staged_app = _stage_app(app_name, app_path, Path(temp_dir))
            command = [
                str(ADK),
                "deploy",
                "agent_engine",
                f"--project={project}",
                f"--region={region}",
                f"--display_name={display_name}",
                f"--env_file={env_file}",
                str(staged_app),
            ]
            if os.getenv("ENABLE_CLOUD_TRACE", "").casefold() == "true":
                command.insert(-1, "--otel_to_cloud")
            subprocess.run(command, cwd=ROOT, check=True)


if __name__ == "__main__":
    main()
