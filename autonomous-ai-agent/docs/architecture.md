# Architecture & design

## Components
- **Web client**: responsive intake, assessment, request history, approval and sandbox actions.
- **FastAPI**: REST endpoints for intake, request list/detail, approval and simulated investigation.
- **Orchestrator**: contextual question selection, provisional classification, PRD synthesis, workflow transition.
- **LLM adapter**: optional OpenAI JSON mode; fallback heuristics ensure offline demo.
- **SQLite**: request records, conversation messages and append-style event history.
- **Sandbox adapters**: deliberately simulated evidence; production integrations are not wired.

## State model
`discovery -> ready_for_review -> approved -> investigated` (bug path); statuses are persisted.
Classification is provisional and can be revisited when follow-up context arrives. Conflicts are
preserved in context and block unilateral overwrite.

## Safety boundaries
No deployment, production DB writes, real ticket creation, external notifications, or source
repository mutation. Future adapters should enforce RBAC, scoped credentials, idempotency,
rate limits, approval gates, immutable audit events and rollback.

## Scale-up
Replace SQLite with PostgreSQL; use a durable queue for long-running tool jobs; store artifacts
in object storage; add vector retrieval with source/version metadata; use OpenTelemetry traces;
add per-tool authorization and policy checks; separate planner from executor; support sandbox
containers and CI adapters.
