# Release status

TrustGate implements the full modular monolith MVP: versioned Trust Passports, deterministic policy evaluation (`TG-001` through `TG-012`), Vendor Risk Diff, Evidence Guard Lite, human authorization with optimistic concurrency, audit history, Streamable HTTP MCP endpoint (`/mcp`), and a bright, light-only interactive React workspace with click sound feedback and reduced-motion support.

| Milestone | Current status | Notes |
| --- | --- | --- |
| Repository and development environment | Completed | `.venv`, `frontend`, `e2e`, Alembic, Docker, and Render config ready |
| MCP to persistent request | Verified locally | Official Python SDK `mcp==2.3.0` Streamable HTTP with `x-api-key` and `Bearer` auth, 5 constrained tools, idempotency |
| Deterministic evaluation and human authorization | Verified locally | 12-rule engine, Evidence Guard Lite expiry/review checks, atomic approval and immutable passport versions |
| Light theme, interactive review and click feedback | Verified locally | Light-only theme, tactile spring animations, Web Audio click synthesis, persistent mute, visible focus, reduced motion |
| Integration and browser verification | Verified locally | `python -m pytest` (23 tests) and Playwright E2E + visual screenshot review passed |
| Docker & PostgreSQL container verification | Verified locally | `docker compose up --build -d --wait`, `verify_deployment.py http://localhost:8000`, and `verify_postgres.py` passed |
| Public HTTPS and live Claude connection | Requires deployment credentials and a Claude account | Render blueprint + Supabase PostgreSQL guide documented; awaiting hosting deploy and live Claude connector test |

See [TEST_REPORT.md](TEST_REPORT.md) for exact verified commands and outputs, and [SUBMISSION_CHECKLIST.md](SUBMISSION_CHECKLIST.md) for remaining public deployment and demonstration steps.
