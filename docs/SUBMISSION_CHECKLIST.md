# Volopay Assignment Submission Checklist

Use this checklist to verify and finalize the public submission for **TrustGate** (*Approve the scope. Verify the evidence.*).

## 1. Public Endpoints & Credentials

| Item | Status | Value / Action |
| --- | --- | --- |
| Live Application URL | `NOT IMPLEMENTED / PENDING DEPLOY` | Deploy via `render.yaml` + Supabase PostgreSQL (`https://YOUR-ACTUAL-HOST/`) |
| Remote MCP Endpoint URL | `NOT IMPLEMENTED / PENDING DEPLOY` | `https://YOUR-ACTUAL-HOST/mcp` |
| Health & Readiness Endpoints | `IMPLEMENTED BUT NOT VERIFIED` (publicly) | `/healthz` and `/readyz` verified locally; verify over HTTPS after Render deploy |
| Evaluator Browser Credentials | `PRIVATE` | Share `DEMO_REVIEWER_EMAIL` and `DEMO_REVIEWER_PASSWORD` via password manager (never commit to Git) |
| Private MCP Connector Token | `PRIVATE` | Share `MCP_CONNECTOR_TOKEN` separately via password manager; header `x-api-key` (or `Authorization: Bearer`) |
| Founder Demo Video (< 5 min) | `PENDING RECORDING` | Record using [DEMO_SCRIPT.md](DEMO_SCRIPT.md) and insert URL before submitting |

## 2. Core Assignment Requirements Status

| Requirement | Status | Evidence |
| --- | --- | --- |
| Original paid B2B SaaS concept (not a shop/builder) | `VERIFIED` | Continuous vendor risk drift & Trust Passport governance ([BUSINESS_MODEL.md](BUSINESS_MODEL.md)) |
| No AI model inference / no LLM API keys inside app | `VERIFIED` | Zero LLM dependencies or provider keys in `backend/requirements.in` or `.env.example` |
| Remote MCP server using official Python SDK | `VERIFIED` (locally) | `mcp==2.3.0` Streamable HTTP on `/mcp`; tested in `backend/tests/mcp/test_protocol.py` and `e2e/tests/review.spec.js` |
| Claude custom connector live verification | `BLOCKED` (external account) | Requires deployed HTTPS URL + active Claude account; instructions in [MCP_SETUP.md](MCP_SETUP.md) |
| Human inspection, Risk Diff, editing, and approval | `VERIFIED` (locally) | Verified in `backend/tests/test_workflow.py` and Playwright E2E `e2e/tests/review.spec.js` |
| Bright, light-only UI with animations & button click sounds | `VERIFIED` (locally) | Verified visually in screenshots and Playwright `colorScheme: 'dark'` + `OscillatorNode` checks |
| Public internet deployment (Render + PostgreSQL) | `BLOCKED` (external credentials) | `Dockerfile`, `render.yaml`, `scripts/verify_deployment.py` ready; requires Render & Supabase accounts |

## 3. Claude Custom Connector Steps

1. In Claude, open **Connectors** → **Add custom connector**.
2. Name: `TrustGate`, URL: `https://YOUR-ACTUAL-HOST/mcp`.
3. Authentication: choose **API key** / **Request headers**, set header `x-api-key` to the privately shared `MCP_CONNECTOR_TOKEN` (or `Authorization: Bearer <token>`).
4. Enable TrustGate in a new chat and run the demonstration prompt below.

## 4. Primary Demonstration Prompt

> We are planning to upgrade NovaDesk AI from its current document productivity subscription to a ₹6,00,000 annual subscription. Our marketing team wants to integrate the vendor with our production CRM, provide access to customer information and allow the vendor to update CRM records. The proposed data-retention period is 365 days.
>
> Retrieve NovaDesk AI's current Trust Passport using the TrustGate connector. Create a procurement change request containing the proposed scope and compare it with the existing authorization. Preserve any information that is not explicitly changed according to TrustGate's documented scope semantics.
>
> Do not approve the request. Submit it for human security review and return the request ID, detected policy issues, clearance status and direct TrustGate application link.

## 5. Post-Deploy Verification Commands

Run these once Render and Supabase PostgreSQL are live:

```sh
python scripts/verify_deployment.py https://YOUR-ACTUAL-HOST
cd backend
MCP_CONNECTOR_TOKEN="<private-token>" python -m app.mcp.verify https://YOUR-ACTUAL-HOST/mcp --submit --title "Evaluator verification" --idempotency-key "deploy-verify-01"
```

## 6. Known Limitations

- Single workspace policy catalog (`TG-001` through `TG-012`) and INR minor units (`paise`).
- Evidence Guard Lite manages metadata, dates, and human acceptance rather than uploaded binary files or cryptographic document verification.
- Login rate limiter (`12 attempts/min/IP`) is process-local; horizontal multi-replica scaling would require shared storage (e.g., Redis).
- Render Free plan may sleep after inactivity, requiring ~30–60s cold-start wakeup before live evaluator demos.
