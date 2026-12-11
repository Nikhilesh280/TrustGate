# Verification and Test Report

This report records the commands executed against the final TrustGate repository state, observed pass/fail counts, visual verification results, and external dependencies that require operator credentials.

## Executed Checks (Final Verification)

| Suite | Command | Result | Scope & Conditions |
| --- | --- | --- | --- |
| Backend unit, workflow, security & MCP protocol | `cd backend; ..\.venv\Scripts\python.exe -m pytest -v` | **25 passed** (8.29s) | Isolated SQLite databases; covers policy catalog `TG-001`–`TG-012`, unknown fields, evidence expiry, passport versioning, optimistic concurrency, RBAC (`REVIEWER` vs `VIEWER`), workspace isolation/IDOR, password change & workspace user management, rate limiting (`429`), payload limit (`413`), secret redaction, MCP Streamable HTTP (`legacy` & `auto` modes, `x-api-key` & `Bearer` auth), `RENDER_EXTERNAL_URL` origin fallback, and HTTPS Claude origin validation |
| Frontend install, lint, typecheck & build | `cd frontend; npm ci; npm run lint; npm run build` | **Passed** (0 errors) | `eslint src`, `tsc --noEmit`, and `vite build` (`dist/index.html`, CSS `31.65 kB`, JS `368.89 kB`) |
| Browser end-to-end & visual checks | `$env:CHROMIUM_PATH = "C:\Program Files\Google\Chrome\Application\chrome.exe"; .venv\Scripts\python.exe scripts/browser_checks.py` | **2 passed** (20.8s) | Isolated seeded SQLite database + live Uvicorn server (`127.0.0.1`); verifies login, MCP submission appearing via polling, Risk Diff & filter tabs, scope editing & reevaluation, approval & Passport v2 creation + v1 preservation, Evidence Guard filter, MCP Connect zero-AI notice, Audit history, Team & access (add workspace member, change password, sign in as added user), logout, mobile `390x844` zero overflow, light-only `colorScheme` under `prefers-color-scheme: dark`, `prefers-reduced-motion: reduce`, and `OscillatorNode` click sound synthesis + persistent mute |
| Visual screenshot inspection | Inspected `docs/workspace.png` and `risk-diff.png` | **Passed** | Confirmed crisp visibility, light-only workspace & navigation, aligned cards, readable Instrument Serif headings, and zero overlapping or truncated controls |
| Docker multi-stage build & live Compose probe (prior commit `b082515`) | `docker compose up --build -d --wait`; `.venv\Scripts\python.exe scripts/verify_deployment.py http://localhost:8000` | **Passed (prior commit)** | Ran prior to the `RENDER_EXTERNAL_URL` fallback update; built `trustgate-web` image cleanly; `trustgate-db-1` and `trustgate-web-1` healthy; `/`, `/vendors`, `/requests`, `/healthz`, `/readyz` returned `200`; `/mcp` without auth returned `401` |
| PostgreSQL migration, MCP & persistence workflow (prior commit `b082515`) | `Get-Content -Raw scripts/verify_postgres.py \| docker compose exec -T web python -` | **Passed (prior commit)** | Ran prior to the `RENDER_EXTERNAL_URL` fallback update; temporary PostgreSQL DB created on `db` service; ran `alembic upgrade head`, `app.seed`, MCP 5-tool discovery + submission (`HOLD`), REST scope edit + approval (`CLEARED`), idempotent re-seed, server restart, passport v1/v2 preservation, and audit trail check |
| Secret & AI-provider key scan | `Select-String` across `backend\app\*.py`, `backend\app\mcp\*.py`, `frontend\src\*.ts`, `frontend\src\*.tsx` | **0 matches** | Confirmed zero hardcoded credentials and zero OpenAI/Anthropic/Gemini SDKs or API keys |
| Public Render + Supabase HTTPS probe | `.venv\Scripts\python.exe scripts/verify_deployment.py https://trustgate-g0p9.onrender.com` | **Passed** | `200` on `/`, `/vendors`, `/requests`, `/healthz`, and `/readyz` (Supabase PostgreSQL connected & seeded); `401` on unauthenticated `/mcp` |
| Live Claude custom connector workflow | Claude Desktop custom connector → `https://trustgate-g0p9.onrender.com/mcp` (`Authorization: Bearer`) | **Passed** | Submitted live proposal from Claude, inspected blocking `TG-003` and review findings `TG-001`/`TG-006` in browser, edited integrations to allowed internal catalog, saved revision, and recorded human approval |

## Remaining Action Before Submission

| Item | Status | Reason / Required Action |
| --- | --- | --- |
| Supabase database password rotation | **Recommended before evaluator sharing** | Rotate the temporary Supabase password to a fresh 20+ character random alphanumeric password and update `DATABASE_URL` in Render Environment settings |
| Founder demonstration video (< 5 minutes) | **Pending recording** | Script prepared in [DEMO_SCRIPT.md](DEMO_SCRIPT.md); ensure Render is warmed via `/readyz` before recording |

## Known Limitations

- **Single workspace policy set & INR currency**: Policy thresholds (30-day retention, allowed internal integrations, INR minor units) are global across the workspace.
- **Metadata-only Evidence Guard Lite**: Tracks references, issue/expiry dates, and human acceptance; uploaded file storage and SHA-256 verification remain P2 extensions.
- **Process-local login rate limiting**: `12 attempts/min/IP` state lives in Python process memory; multi-instance horizontal scaling would require a shared store.
- **Render Free tier cold starts**: Free Render services sleep after inactivity; warm `/readyz` before evaluator sessions.
