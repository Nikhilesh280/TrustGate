# Architecture

TrustGate runs a React application, FastAPI routes and an MCP Streamable HTTP endpoint on one origin. A Python service layer performs the business transactions. PostgreSQL stores the authoritative workspace state. The browser and external Claude connector obtain decisions from the same Python policy evaluator.

```mermaid
flowchart LR
    C[Claude] -->|x-api-key over HTTPS| M[MCP tools]
    H[Reviewer browser] -->|Session cookie| R[REST API]
    M --> S[Workspace services]
    R --> S
    S --> P[Deterministic policy]
    S --> D[(PostgreSQL)]
```

## Request lifecycle

1. A user asks Claude to read the current passport. The connector verifies the credential and executes a workspace-filtered query.
2. A proposal specifies its base version. The service loads that version, overlays explicit scope fields, stores the request and writes an audit event. It returns the resulting evaluation and direct review URL. Scoped idempotency keys protect retries.
3. While a page is active, TanStack Query refreshes server data approximately every 6.5 seconds and on window focus. The review screen displays the server’s scope comparison, then submits human edits using the observed revision.
4. The decision transaction locks the vendor and request on PostgreSQL. It rechecks the revision, base passport, policy and evidence. Approval writes a terminal decision, a new passport, the request state and an audit event. Rejection writes the decision, state and audit event. A failed transaction rolls back.
5. Current vendor clearance is evaluated on read. A passport can require review if its accepted evidence basis changes, even when the vendor’s scope stays the same. Historical decisions retain their reviewed evaluation.

## Code map

| Component | Responsibility |
| --- | --- |
| `frontend/src/` | Reviewer navigation, forms, risk comparison, data fetching, click sounds and motion. |
| `backend/app/api.py` | Human sessions, reviewer operations, workspace summaries and evidence review. |
| `backend/app/mcp/` | Authenticated Streamable HTTP, five constrained tools, credential management and remote verification. |
| `backend/app/schemas.py` | Allowed input fields, enums, units and validation. |
| `backend/app/services.py` | Workspace filtering, idempotency, transitions and version issuance. |
| `backend/app/policy.py` | Diff rows, spending changes, finding severities and evidence validity. |
| `backend/app/db.py`, `models.py`, `migrations/` | Database connection lifecycle, relational mappings and versioned schema. |

## Operational boundaries

The Docker image builds frontend assets once and serves them alongside the API. MCP uses the official Python SDK in stateless HTTP mode with a host-managed lifespan. SQLite supports isolated tests and development. Production configuration requires PostgreSQL. The application can evaluate and authorize a saved request after Claude disconnects.

The evaluator workspace is small enough to evaluate records synchronously. Dashboard totals currently iterate workspace records, and list results use bounded pagination. Before larger deployments, measure query volume and contention and batch summaries as needed. A shared rate limiter would allow consistent limits across replicas. Scheduled notifications, separate evidence object storage, organization-specific policies and SSO are potential extensions. [Deployment](DEPLOYMENT.md)
