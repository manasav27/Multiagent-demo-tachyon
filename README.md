# Conference Booking Assistant

A backend-only conference room booking system built with Python 3.12, Google ADK 2.3,
SQLite, and `uv`. Natural-language interpretation and tool calling are handled by the
LLM through ADK agents; there is no custom command parser and no frontend.

## What it demonstrates

- Sequential execution: availability, access, duration, and reservation agents run one by one.
- Parallel execution: access, availability, and duration specialists run concurrently.
- Human in the loop: ADK pauses before the write-enabled reservation tool.
- Database retrieval: employee, room, and reservation data are read from SQLite tools.
- Computation: meeting duration is calculated deterministically from ISO date-times.
- Persistence: confirmed reservations and audit records are committed transactionally.

## Project structure

```text
.
├── pyproject.toml                 uv dependencies and build configuration
├── uv.lock                        reproducible dependency lock
├── Dockerfile                     optional ADK API server container
├── .env.example                   environment template
├── src/conference_booking_parallel/
│   └── agent.py                   ADK app for the parallel flow
├── src/conference_booking_sequential/
│   └── agent.py                   ADK app for the sequential flow
├── src/conference_booking_assistant/
│   ├── agents/
│   │   ├── multiagents/           the LLM specialist agents
│   │   │   ├── access_agent.py
│   │   │   ├── availability_agent.py
│   │   │   ├── duration_agent.py
│   │   │   └── reservation_agent.py
│   │   └── prompts.py             shared agent instructions
│   ├── workflows/
│   │   ├── root_agent.py           shared ADK app/root workflow builders
│   │   ├── sequential_workflow.py  one-by-one specialist execution
│   │   └── parallel_workflow.py    concurrent specialist checks
│   ├── config/settings.py         environment-only settings
│   ├── database/                  SQLite schema, connection, repository
│   ├── tools/                     typed functions selected and called by the LLM
│   ├── utils/logger.py            shared logger
│   ├── requirements.txt           Agent Engine runtime dependencies
│   └── .agent_engine_config.json  Agent Engine metadata
├── scripts/
│   ├── init_database.py           idempotent local database initialization
│   ├── show_database.py           persistence demonstration
│   └── deploy_agent_engine.py     deployment wrapper
├── samples/prompts.md
└── tests/                         mirrors agent/database/tool behavior
```

## Setup with uv

Prerequisites: `uv` and a Google Cloud project with Vertex AI enabled.

```powershell
uv python install 3.12
uv sync --all-groups
Copy-Item .env.example .env
```

Edit `.env` and replace the placeholders:

```dotenv
GOOGLE_GENAI_USE_VERTEXAI=TRUE
GOOGLE_CLOUD_PROJECT=your-project-id
GOOGLE_CLOUD_LOCATION=us-central1
```

For deployed runtimes, do not ship a service-account JSON key or `GOOGLE_API_KEY`.
Grant the runtime service account access to Vertex AI and let Google Application
Default Credentials resolve inside GCP. For local development, authenticate with
`gcloud auth application-default login` or point `GOOGLE_APPLICATION_CREDENTIALS`
at a local-only key file outside the repository. Never commit `.env`; it is
gitignored.

The database initializes automatically when ADK loads the app. To initialize it explicitly:

```powershell
uv run python scripts/init_database.py
```

## Test locally with ADK Web

Run from the repository root:

```powershell
uv run adk web src
```

Open the URL printed by ADK, then select either `conference_booking_parallel` or
`conference_booking_sequential`. Use the prompts in [`samples/prompts.md`](samples/prompts.md).
No application UI is included; ADK Web is only the required local development/test harness.

For the parallel app, watch the event trace:

1. `booking_workflow_parallel` starts as the ADK root workflow.
2. `validation_join` waits for `access_checker`, `availability_checker`, and
   `duration_calculator` concurrently.
3. `reservation_creator` reviews the check results and requests `create_reservation`.
4. ADK Web asks a human to approve or reject the write.
5. On approval, SQLite receives the reservation and an audit-log row.

For the sequential app, watch the event trace:

1. `booking_workflow_sequential` starts as the ADK root workflow.
2. `availability_checker`, `access_checker`, and `duration_calculator` run one by one.
3. `reservation_creator` requests `create_reservation` confirmation.

Inspect persistence with:

```powershell
uv run python scripts/show_database.py
```

Run automated checks:

```powershell
uv run ruff check .
uv run pytest --cov=conference_booking_assistant
```

## Database rules

Seeded users are `alice@company.com` (level 2), `bob@company.com` (level 1), and
`carol@company.com` (level 3). Seeded rooms are Lotus (level 1, capacity 6), Orchid
(level 2, capacity 12), and Boardroom (level 3, capacity 20).

The final write opens `BEGIN IMMEDIATE` and rechecks employee status, room access,
capacity, and time overlap. This prevents a race between the parallel preflight check and
the confirmed insert.

## Deploy to GCP Agent Engine

Enable Vertex AI and authenticate, then set project/location in `.env` and run:

```powershell
uv run python scripts/deploy_agent_engine.py
```

The wrapper invokes ADK 2.3's supported `adk deploy agent_engine` flow and uses
`src/conference_booking_assistant/.agent_engine_config.json` plus the packaged runtime
requirements.

Important: SQLite is durable for local execution. Agent Engine's local filesystem is
instance-scoped and must not be treated as durable multi-instance production storage. This
project keeps persistence behind `database/repository.py`, so a production deployment can
replace SQLite with Cloud SQL without changing the agent graph or tool contracts.
