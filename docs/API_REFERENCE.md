# Browser and clearance API

The REST prefix is `/api/v1`. JSON mutations use `Content-Type: application/json` and `X-Requested-With: TrustGate`. When present, the browser’s `Origin` must equal `APP_BASE_URL`. The login response sets an HttpOnly session cookie for the API path. All subsequent workspace calls use that cookie. The MCP credential belongs to the separate `/mcp` protocol endpoint.

## Routes

Paths below are relative to `/api/v1`. A signed-in viewer can use read operations. A reviewer can also change workspace records.

| Method and path | Input and result |
| --- | --- |
| `POST /auth/login` | Send `email` and `password`. Returns `id`, `email`, `role` and `workspace`. |
| `GET /auth/me`, `POST /auth/logout` | Read the session identity or revoke its current session. |
| `POST /auth/change-password` | Verify `current_password` and update to a 12+ character `new_password`, revoking other sessions. |
| `GET /users`, `POST /users`, `PATCH /users/{id}` | Reviewer-only workspace user listing, creation (`email`, `password`, `role`), and role/active updates. |
| `GET /vendors`, `POST /vendors` | Search with optional `search`, or create a vendor with `name`, `category`, `owner`, optional `description` and a complete `scope`. Creation issues its first passport. |
| `GET /vendors/{id}`, `PATCH /vendors/{id}` | Inspect or update vendor metadata. |
| `GET /vendors/{id}/passport`, `GET /vendors/{id}/passports` | Retrieve the current passport or a newest-first list of versions. |
| `GET /passports/{id}` | Read one historical version and its evidence snapshot. |
| `GET /vendors/{id}/clearance` | Returns current vendor clearance, passport version, outstanding requirements and evaluation time. |
| `GET /requests`, `POST /requests` | List by optional `vendor_id`, or submit the body illustrated below. |
| `GET /requests/{id}`, `PATCH /requests/{id}` | Read proposed and approved scope, evaluation and decision, or send `revision`, `proposed_scope` and optional updated title and description. |
| `GET /requests/{id}/diff`, `GET /requests/{id}/clearance`, `POST /requests/{id}/evaluate` | Return the request evaluation with `diff`, `findings`, `clearance`, severity counts and spending comparison. |
| `POST /requests/{id}/approve`, `POST /requests/{id}/reject` | Send the observed `revision` and a `reason`. Set `confirm_reviews` to true when explicitly accepting review findings. Returns the updated request. |
| `GET /evidence`, `GET /vendors/{id}/evidence` | Retrieve evidence across the workspace or for one vendor. |
| `POST /vendors/{id}/evidence` | Supply `title`, `evidence_type`, `reference`, `issued_at` and `expires_at`. Dates use YYYY-MM-DD. The record starts pending review. |
| `PATCH /evidence/{id}` | Send the complete evidence fields plus observed `revision`. A material edit requires fresh human review. |
| `POST /evidence/{id}/review` | Supply `revision`, `status` of ACCEPTED or REJECTED, and an optional `reason`. Only current evidence can be accepted. |
| `GET /dashboard/summary` | Return vendor counts, pending and held requests, evidence states, spend under review, recent requests and audit events. Open spend sums the current authorization once per vendor with a pending request. |
| `GET /audit` | Read chronological events, newest first. |

The vendor list, request list, passport history, workspace evidence list and audit list accept `limit` from 1 to 100 and `offset` from 0 to 100000. REST list responses are arrays. Health endpoints are absolute paths. `GET /healthz` reports process liveness and `GET /readyz` reads the workspace table to check database readiness.

## Proposal example

Replace the vendor ID and version with the values retrieved from the current passport. A REST submission sends the object directly. MCP wraps this object in the tool argument `request`.

```json
{
  "vendor_id": "CURRENT-VENDOR-ID",
  "base_version": 1,
  "title": "Review CRM subscription upgrade",
  "description": "Marketing requests write access for the upgraded subscription.",
  "proposed_scope": {
    "data_categories": ["INTERNAL_DOCUMENTS", "CUSTOMER_PERSONAL"],
    "permission": "WRITE",
    "integrations": ["internal_storage", "production_crm"],
    "retention_days": 365,
    "annual_spend_minor": 60000000
  },
  "idempotency_key": "procurement-upgrade-001"
}
```

An unchanged `ai_training` and `business_purpose` inherit from the base. Lists replace the entire prior list. A null value records an unknown. Read `workflow_status` for the human decision state and `evaluation.clearance` for the current policy outcome.

## Error handling

REST errors include `error.code`, `error.message` and `error.correlation_id`. Validation errors also identify fields. A 401 requires sign-in, a 403 indicates a permission or origin mismatch, and a 404 can indicate an inaccessible workspace record. A 409 means refresh the record and review its state or policy findings before resubmission. A 413 indicates the input was too large, 422 identifies invalid fields and 429 limits repeated login attempts. Database unavailability returns 503. [MCP setup](MCP_SETUP.md)
