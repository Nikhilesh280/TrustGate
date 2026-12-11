# Database

Production uses PostgreSQL through SQLAlchemy and psycopg. The same mappings use JSONB on PostgreSQL and JSON on SQLite. The configured connection pool checks connection health before reuse. Scope and policy comparisons use integer minor currency units. Timestamp columns use timezone-aware values, while expiry dates use the UTC calendar date.

| Table | Purpose and constraints |
| --- | --- |
| `workspaces` | Tenant identity with a unique name. |
| `users` | Workspace membership, globally unique normalized email, password hash, role and active flag. |
| `sessions` | Session-token digest, user reference and absolute expiry. Logout removes the row. |
| `connectors` | Unique token digest, workspace reference, scopes, activation, expiry and last use. |
| `vendors` | Workspace metadata, currency and unique vendor code. Names are unique per workspace. |
| `passports` | Approved scope, expiry, reviewer, evidence snapshot, policy version and originating decision when applicable. Each vendor/version pair is unique. |
| `change_requests` | Base passport, complete proposed scope, source, workflow state, optimistic revision and retry fingerprint. The idempotency key is unique within a workspace and source when supplied. |
| `evidence` | Vendor, evidence type, human-readable reference, validity dates, review details and optimistic revision. |
| `decisions` | One terminal decision per request. Captures reviewer, reason, reviewed revision and passport, evaluation and accepted evidence references. |
| `audit` | Workspace, actor, action, entity reference, timestamp and a human-readable event detail. |

## Scope and history

Requests and passports store complete scope documents. Data categories and integrations are normalized as sets. Omitting a field in a new proposal inherits from its base passport. Omitting a field while editing preserves the current proposed value. The typed fields cover data categories, permission, integrations, AI training, retention, annual spending and business purpose.

Each approval appends a new passport. Application routes expose previous passports read-only. Evidence snapshots identify accepted records and their revision numbers. Evidence rows and undecided proposals are updated in place. An edit audit event identifies the revision and actor. The release does not maintain a complete content snapshot of every intermediate draft or evidence revision.

## Migration and seeding

With the project environment active, set the intended `DATABASE_URL`, change to `backend` and run the following.

```sh
python -m alembic upgrade head
python -m app.seed
```

Seeding reads the reviewer and connector credentials from the private environment. The fictional workspace includes five vendors and separate evidence and renewal scenarios. A subsequent seed of an existing workspace leaves its records in place. Changing a seed variable alone does not rotate an existing credential. Use the operator procedure in [MCP setup](MCP_SETUP.md).

PostgreSQL uniqueness constraints, database transactions, row locks and revision checks protect decisions and versions. Local SQLite behavior differs under concurrent writers. Use PostgreSQL for production and verify backups and restoration with the selected hosting provider. [Deployment](DEPLOYMENT.md)
