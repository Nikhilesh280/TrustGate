# Security model

The browser authenticates a human. Claude authenticates a connector for one fictional workspace. The server derives workspace and role from the authenticated identity, applies those constraints to records, and calculates authorization in its own transaction.

| Identity | Capabilities |
| --- | --- |
| Viewer | Read workspace vendors, proposals, evidence, decisions and history. |
| Reviewer | Viewer access plus human submissions, scope editing, evidence review and final decisions. |
| MCP connector | Discover tools and read workspace records with `read`. Submit proposals with `submit`. Its tool catalog exposes no human decision action. |

## Browser controls

- Argon2id protects passwords at rest. Login responses use a generic credential error. Unknown users undergo dummy password verification.
- Each successful login generates a random session token. The database stores its SHA-256 digest. The eight-hour cookie is HttpOnly, SameSite Strict and scoped to `/api/v1`. Production enables Secure. Every request checks expiry and the active user. Logout deletes the database session.
- CSRF defenses combine SameSite Strict cookies, a required custom header on mutations and an exact-origin check when the request includes Origin. The application serves the browser on the same origin. REST mutation payloads are bounded at 128 KiB.
- The response boundary sets nosniff, frame denial, same-origin referrer policy and request IDs. Production sends HSTS. Application pages restrict scripts and connections to self. API and MCP responses disable caching.
- Login allows 12 attempts per minute per observed client address using bounded process-local state. The effective client address depends on the hosting proxy configuration. Multiple service processes maintain independent counters.

## Connector controls

The `x-api-key` header carries a high-entropy workspace credential. Database records store its digest, scopes, active flag and optional expiry. The endpoint authenticates before SDK discovery. Each tool rechecks its required scope inside the database transaction. The SDK restricts Host and Origin using the configured application origin and limits the protocol body to 64 KiB. The five registered tools read vendor state or submit proposals.

Rotate credentials through the operator command, deliver the replacement in a private password manager and update Claude’s configuration. A shared connector identifies the connector in the audit log. Human actions record the signed-in user. [Credential rotation](MCP_SETUP.md)

## Authorization integrity

Application queries bind record IDs to the authenticated workspace. PostgreSQL row locks, revision checks and uniqueness constraints serialize competing decisions. The review path recalculates current evidence and policy before committing. A stale base or blocking rule prevents approval. Review findings require affirmative human acknowledgement. The server derives the source indicator and decision actor.

Evidence Guard stores references and human review metadata. The evaluator remains responsible for checking the underlying document and issuing organization. The application neither retrieves nor executes user-provided references.

## Release limits

Workspace isolation is enforced in application queries. The release has no PostgreSQL row-level security, SSO, MFA, public unauthenticated signup or self-service recovery. Authorized reviewers can add workspace members and manage their roles or active state inside the workspace, and signed-in users can change their own passwords. A privileged database operator can alter database records, including audit history. Logging and credential controls do not constitute a compliance certification. Operate the demo in its fictional workspace, use TLS to the database and host, and verify backup retention and access separately with the hosting provider.
