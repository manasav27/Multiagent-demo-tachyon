# Repository guidance

- Use `uv`; do not use `pip`.
- Production code belongs under `src/conference_booking_assistant`.
- Keep natural-language interpretation and routing in ADK LLM agents.
- Keep deterministic authorization, time calculations, and database invariants in tools.
- All write operations must remain behind ADK human confirmation.
- Tests should mirror the production module being changed.
