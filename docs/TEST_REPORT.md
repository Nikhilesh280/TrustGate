# Verification and Test Report

This report records the commands executed against the final TrustGate repository state, observed pass/fail counts, visual verification results, and external dependencies that require operator credentials.

## Executed Checks (Final Verification)

| Suite | Command | Result | Scope & Conditions |
| --- | --- | --- | --- |
| Backend unit, workflow, security & MCP protocol | `cd backend; ..\.venv\Scripts\python.exe -m pytest -v` | **24 passed** (9.57s) | Isolated SQLite databases; covers policy catalog `TG-001`–`TG-012`, unknown fields, evidence expiry, passport versioning, optimistic concurrency, RBAC (`REVIEWER` vs `VIEWER`), workspace isolation/IDOR, password change & workspace user management, rate limiting (`429`), payload limit (`413`), secret redaction, and MCP Streamable HTTP (`legacy` & `auto` modes, `x-api-key` & `Bearer` auth) |
| Frontend install, lint, typecheck & build | `cd frontend; npm run format; npm run lint; npm run build` | **Passed** (0 errors) | `eslint src`, `tsc --noEmit`, and `vite build` (`dist/index.html`, CSS `31.65 kB`, JS `368.89 kB`) |
| Browser end-to-end & visual checks | `$env:CHROMIUM_PATH = "C:\Program Files\Google\Chrome\Application\chrome.exe"; .venv\Scripts\python.exe scripts/browser_checks.py` | **2 passed** (20.9s) | Isolated seeded SQLite database + live Uvicorn server (`127.0.0.1`); verifies login, MCP submission appearing via polling, Risk Diff & filter tabs, scope editing & reevaluation, approval & Passport v2 creation + v1 preservation, Evidence Guard filter, MCP Connect zero-AI notice, Audit history, Team & access (add workspace member, change password, sign in as added user), logout, mobile `390x844` zero overflow, light-only `colorScheme` under `prefers-color-scheme: dark`, `prefers-reduced-motion: reduce`, and `OscillatorNode` click sound synthesis + persistent mute |
| Visual screenshot inspection | Inspected `sign-in.png`, `docs/workspace.png`, `risk-diff.png`, `team-access.png`, and `mobile-overview.png` | **Passed** | Confirmed crisp visibility, light-only workspace & navigation, aligned cards, readable Instrument Serif headings, and zero overlapping or truncated controls |
| Docker multi-stage build & live Compose probe | `docker compose up --build -d --wait`; `.venv\Scripts\python.exe scripts/verify_deployment.py http://localhost:8000` | **Passed** | Built `trustgate-web` image cleanly; `trustgate-db-1` and `trustgate-web-1` healthy; `/`, `/vendors`, `/requests`, `/healthz`, `/readyz` returned `200`; `/mcp` without auth returned `401` |
| PostgreSQL migration, MCP & persistence workflow | `Get-Content -Raw scripts/verify_postgres.py \| docker compose exec -T web python -` | **Passed** | Temporary PostgreSQL DB created on `db` service; ran `alembic upgrade head`, `app.seed`, MCP 5-tool discovery + submission (`HOLD`), REST scope edit + approval (`CLEARED`), idempotent re-seed, server restart, passport v1/v2 preservation, and audit trail check |
| Secret & AI-provider key scan | PowerShell `Select-String` across tracked source/doc/config files (excluding `.env`, binaries, lockfiles) | **0 matches** | Confirmed zero hardcoded credentials and zero OpenAI/Anthropic/Gemini API keys |

## Unverified / External Dependencies

| Item | Status | Reason / Required Action |
| --- | --- | --- |
| Public HTTPS deployment (Render + Supabase PostgreSQL) | **Blocked (external accounts)** | Deployment config (`Dockerfile`, `render.yaml`, `scripts/verify_deployment.py`) is complete; requires Supabase PostgreSQL `DATABASE_URL` and Render service provisioning |
| Live Claude custom connector test | **Blocked (external account & HTTPS host)** | Requires public HTTPS `/mcp` URL and an active Claude Pro/Max/Team/Enterprise account; SDK protocol integration tests pass against both SQLite and PostgreSQL, which does not substitute for live Claude cloud testing |
| Founder demonstration video (< 5 minutes) | **Pending recording** | Script prepared in [DEMO_SCRIPT.md](DEMO_SCRIPT.md) |

## Known Limitations

- **Single workspace policy set & INR currency**: Policy thresholds (30-day retention, allowed internal integrations, INR minor units) are global across the workspace.
- **Metadata-only Evidence Guard Lite**: Tracks references, issue/expiry dates, and human acceptance; uploaded file storage and SHA-256 verification remain P2 extensions.
- **Process-local login rate limiting**: `12 attempts/min/IP` state lives in Python process memory; multi-instance horizontal scaling would require a shared store.
- **Render Free tier cold starts**: Free Render services sleep after inactivity; warm `/readyz` before evaluator sessions.
