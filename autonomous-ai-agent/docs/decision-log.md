# Decision log

1. **FastAPI + SQLite for MVP** — low setup friction and transparent persistence; production should use Postgres.
2. **Optional LLM with deterministic fallback** — demonstrable without secrets/network; LLM output is JSON-constrained and never treated as proof of tool execution.
3. **Conservative classification** — after-hours calling may be compliance/configuration, not a bug; verify policy first.
4. **No autonomous production mutation** — assignment explicitly prohibits unauthorized production changes; the MVP only simulates investigation.
5. **Approval is explicit** — user action is persisted; approvals do not imply deployment.
6. **Keep contradictions** — preserve stakeholder statements and require decision owner rather than overwrite.
7. **No invented integrations** — logs/repository/CI are labeled simulation until adapters are actually connected.
