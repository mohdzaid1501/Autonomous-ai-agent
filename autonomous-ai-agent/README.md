# Autonomous AI Product & Engineering Agent

A runnable MVP for the AI Engineering assignment. It supports natural-language intake,
contextual clarification, request classification, PRD generation, bug-investigation
simulation, approval-aware actions, SQLite persistence, and an auditable activity log.

## Run locally

```bash
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # optional: add OPENAI_API_KEY
uvicorn app.main:app --reload
```
Open http://127.0.0.1:8000

No API key is required: deterministic heuristics provide a demo fallback. With an API key,
the model is used for contextual analysis and question generation. Never provide production
credentials to a demo deployment.

## Features

- Conversational requirement discovery; avoids repeating answered questions.
- Classification: bug, feature, enhancement, configuration/operations, duplicate.
- Confidence and rationale shown to user; classification can be revised.
- Bug path: expected/actual behavior, simulated investigation evidence, candidate cause,
  validation status, and safe escalation. No production writes.
- Product path: problem framing and evolving PRD with acceptance criteria and metrics.
- SQLite stores conversation, decisions, requests and events.
- Conflict flagging, stakeholder approval state, and explicit audit trail.
- Demo scenarios matching the five mandatory assignment cases.

## Important limitations

This is a local MVP, not a production autonomous coding agent. Logs, repositories, APIs,
ticketing, messaging, and CI are sandbox simulations. It does not make production changes,
open real PRs, or send external follow-ups. Integrations should be implemented behind
least-privilege adapters with approval gates and secrets management.

## Architecture

Browser UI -> FastAPI REST -> orchestration service -> optional LLM adapter
                                  |-> SQLite workflow/event store
                                  |-> sandbox investigation tools

See `docs/architecture.md`, `docs/decision-log.md`, and `docs/evaluation.md`.
