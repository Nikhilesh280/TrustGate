# TrustGate

**Approve the scope. Verify the evidence.**

TrustGate gives procurement and security reviewers a shared answer when an approved vendor asks for more access, a longer retention period or a larger contract. Each vendor has a versioned Trust Passport. Each proposal produces a field-by-field diff, policy findings and a clearance decision that another system can read.

![TrustGate's light reviewer workspace with portfolio clearance, financial exposure and current change requests](docs/workspace.png)

## Try it locally

Install Docker with Compose and Python 3. Run these commands from the repository root. On Windows use `python`. On systems with a `python3` executable use that name instead.

```sh
python scripts/configure.py
docker compose up --build -d --wait
```

Open [TrustGate locally](http://localhost:8000). The private root `.env` contains `DEMO_REVIEWER_EMAIL` and `DEMO_REVIEWER_PASSWORD`. The configuration script creates random local credentials once. The Docker entry point applies migrations and initializes the named fictional workspace. Subsequent launches preserve its records. Stop the services with `docker compose stop`.

Open **Vendor registry → NovaDesk AI** to inspect its original scope. Open **Review queue** to inspect a seeded review or submit a new one manually. **Evidence Guard** shows PayCloud's expired mandatory evidence. The sound control in the header mutes or enables click feedback on this device. The interface respects the system's reduced-motion preference.

## Claude workflow

1. Connect Claude to the public service’s `/mcp` endpoint with the privately issued `x-api-key`. Instructions and verification commands are in the [connector guide](docs/MCP_SETUP.md).
2. Ask Claude to retrieve NovaDesk AI’s passport and propose production CRM write access, customer data, 365-day retention and ₹6,00,000 annual spend. The connector saves a real pending proposal and returns its review URL.
3. Follow the link as a reviewer. Remove prohibited changes, save the revision and inspect the updated policy findings. Approving a permissible change records the reason, reviewed revision and supporting evidence and issues a new passport. Previous versions remain accessible.

The application continues to operate after the conversation ends. Model inference happens in the user's external Claude account. The repository and application require no AI provider keys.

## Implementation

| Location | Responsibility |
| --- | --- |
| `frontend/` | React, TypeScript, Vite, TanStack Query, local font assets, responsive review screens and Web Audio interaction feedback |
| `backend/app/` | FastAPI browser routes, sessions, Pydantic validation, deterministic policy evaluation and transactional workflows |
| `backend/app/mcp/` | Official Python SDK Streamable HTTP endpoint, credential rotation and protocol verification |
| `backend/migrations/` | Alembic schema migrations for PostgreSQL, with SQLite support for isolated checks |
| `e2e/`, `backend/tests/` | Playwright browser workflows, policy tests, authorization and protocol tests |
| `scripts/`, `docs/` | Local startup, deployment checks, implementation notes and submission materials |

The Docker image serves the built web app and both API surfaces from one origin. PostgreSQL stores authoritative state. REST and MCP share the vendor and proposal services. Human mutations require a session, workspace authorization and same-origin request protection. Passports, approval evidence references and decision history are written within the decision transaction. [Architecture](docs/ARCHITECTURE.md) · [Database](docs/DATABASE.md) · [Security model](docs/SECURITY.md) · [API reference](docs/API_REFERENCE.md)

## Development and verification

Use Python 3.12 and Node 22+. Create and activate a virtual environment at the repository root, then install the locked dependencies and build the client.

```sh
python -m pip install -r backend/requirements-dev.txt
npm --prefix frontend ci
npm --prefix frontend run lint
npm --prefix frontend run build
npm --prefix e2e ci
```

With the local configuration generated, `docker compose up -d --wait db` starts PostgreSQL. To use the native API service, stop the Compose web service first. From `backend/` run the following.

```sh
python -m alembic upgrade head
python -m app.seed
python -m uvicorn app.main:app --port 8000
```

Run `python -m pytest -q` from `backend/`. For browser tests, run `npx playwright install chromium` inside `e2e/`, then run `python scripts/browser_checks.py` from the repository root. Alternatively set `CHROMIUM_PATH` to an installed Chrome binary. The browser runner uses a fresh local database and test credentials. CI sets `E2E_DATABASE_URL` to an empty PostgreSQL database. [Test results](docs/TEST_REPORT.md)

## Deployment and submission

Use the supplied Render blueprint with managed PostgreSQL and private evaluator credentials. The [deployment guide](docs/DEPLOYMENT.md) covers environment settings, the production container, smoke checks and cold starts. The [submission checklist](docs/SUBMISSION_CHECKLIST.md) distinguishes locally verified capabilities from external requirements.

This release uses workspace-wide policies, INR contracts, metadata-only evidence, a shared workspace connector and a process-local login rate limit. A reviewer can acknowledge review-level findings. Blocking conditions must be resolved. TrustGate supplies clearance information for procurement integrations. [Product requirements](docs/PRODUCT_REQUIREMENTS.md) · [Business model](docs/BUSINESS_MODEL.md) · [Founder demo script](docs/DEMO_SCRIPT.md)
