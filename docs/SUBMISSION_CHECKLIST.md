# Volopay Assignment Submission Checklist

Use this checklist to verify and finalize the public submission for **TrustGate** (*Approve the scope. Verify the evidence.*).

## 1. Public Endpoints & Credentials

| Item | Status | Value / Action |
| --- | --- | --- |
| Live Application URL | `VERIFIED` | `https://trustgate-g0p9.onrender.com` |
| Remote MCP Endpoint URL | `VERIFIED` | `https://trustgate-g0p9.onrender.com/mcp` |
| Health & Readiness Endpoints | `VERIFIED` (publicly) | `/healthz` and `/readyz` returned HTTP `200` over HTTPS (`scripts/verify_deployment.py`) |
| Evaluator Browser Credentials | `PRIVATE` | Share `DEMO_REVIEWER_EMAIL` and `DEMO_REVIEWER_PASSWORD` via the submission form / password manager (never commit to Git) |
| Private MCP Connector Token | `PRIVATE` | Share `MCP_CONNECTOR_TOKEN` separately; authenticate via `Authorization: Bearer <token>` or `x-api-key: <token>` |
| Founder Demo Video (< 5 min) | `PENDING RECORDING` | Record using [DEMO_SCRIPT.md](DEMO_SCRIPT.md) and insert URL before submitting |

## 2. Core Assignment Requirements Status

| Requirement | Status | Evidence |
| --- | --- | --- |
| Original paid B2B SaaS concept (not a shop/builder) | `VERIFIED` | Continuous vendor risk drift & Trust Passport governance ([BUSINESS_MODEL.md](BUSINESS_MODEL.md)) |
| No AI model inference / no LLM API keys inside app | `VERIFIED` | Zero LLM dependencies or provider keys in `backend/requirements.in` or `.env.example` |
| Remote MCP server using official Python SDK | `VERIFIED` | `mcp==2.3.0` Streamable HTTP on `/mcp`; tested locally (`backend/tests/mcp/test_protocol.py`) and over HTTPS (`401 /mcp` auth gate + live Claude connection) |
| Claude custom connector live verification | `VERIFIED` | Connected `https://trustgate-g0p9.onrender.com/mcp` in Claude via `Authorization: Bearer`, submitted live change request, inspected `TG-003`/`TG-001`/`TG-006`, edited scope, and approved |
| Human inspection, Risk Diff, editing, and approval | `VERIFIED` | Verified locally (`test_workflow.py`, `review.spec.js`) and live on Render + Supabase PostgreSQL |
| Bright, light-only UI with animations & button click sounds | `VERIFIED` (locally) | Verified visually in screenshots and Playwright `colorScheme: 'dark'` + `OscillatorNode` checks |
| Public internet deployment (Render + PostgreSQL) | `VERIFIED` | Live on Render (`https://trustgate-g0p9.onrender.com`) backed by Supabase PostgreSQL (`/readyz` HTTP `200`) |

## 3. Claude Custom Connector Steps

1. In Claude, open **Plugins / Connectors** → **Add custom connector**.
2. Name: `TrustGate`, URL: `https://trustgate-g0p9.onrender.com/mcp`.
3. Authentication: choose **API key** → **Send as: `Authorization: Bearer`** (or **No sign-in** + extra header `x-api-key`) and paste the privately shared `MCP_CONNECTOR_TOKEN`.
4. Enable TrustGate in a new chat (`+` → Connectors) and run the demonstration prompt below.

## 4. Primary Demonstration Prompt

> Note: During pre-submission live verification, `NovaDesk AI` was approved to Passport v2; `CloudBridge` remains untouched at Passport v1 (`CLEARED`), or you can inspect `NovaDesk AI`'s current v2 scope first and propose a further scope change.

> We are planning to upgrade CloudBridge from its current hosted workspace subscription to a ₹7,50,000 annual subscription. Our marketing team wants to integrate the vendor with our production CRM, provide access to customer information and allow the vendor to update CRM records. The proposed data-retention period is 365 days.
>
> Retrieve CloudBridge's current Trust Passport using the TrustGate connector. Create a procurement change request containing the proposed scope and compare it with the existing authorization. Preserve any information that is not explicitly changed according to TrustGate's documented scope semantics.
>
> Do not approve the request. Submit it for human security review and return the request ID, detected policy issues, clearance status and direct TrustGate application link.

## 5. Post-Deploy Verification Commands

Executed against the live Render deployment:

```sh
python scripts/verify_deployment.py https://trustgate-g0p9.onrender.com
```

Optional CLI MCP verification (prompts privately for `MCP_CONNECTOR_TOKEN`):

```sh
cd backend
python -m app.mcp.verify https://trustgate-g0p9.onrender.com/mcp --submit --title "Evaluator verification" --idempotency-key "deploy-verify-01"
```

## 6. Known Limitations

- Single workspace policy catalog (`TG-001` through `TG-012`) and INR minor units (`paise`).
- Evidence Guard Lite manages metadata, dates, and human acceptance rather than uploaded binary files or cryptographic document verification.
- Login rate limiter (`12 attempts/min/IP`) is process-local; horizontal multi-replica scaling would require shared storage (e.g., Redis).
- Render Free plan may sleep after inactivity, requiring ~30–60s cold-start wakeup before live evaluator demos.
