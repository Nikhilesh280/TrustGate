# Connect Claude to TrustGate

The evaluator needs a verified public HTTPS address and a private connector credential for the fictional workspace. Use the application’s **MCP Connect** page or append `/mcp` to its public origin. The endpoint accepts Streamable HTTP. The browser login is separate.

## Add the connector

1. Open **Connectors** in Claude and choose **Add custom connector**. A Team or Enterprise owner adds it from organization settings. Select **Web** if prompted.
2. Enter **TrustGate** and the full HTTPS endpoint ending in `/mcp`. Continue to the authentication settings.
3. Choose **API key** or **No sign-in** with **Request headers** under Advanced. Enter `x-api-key` as the header name with the private credential exactly as issued (the server also accepts `Authorization: Bearer <credential>` if your connector dialog requires a Bearer token).
4. Click **Add**, then **Connect** if prompted. Enable TrustGate in the current chat. Allow the proposal tool when Claude presents its confirmation.

The standard header carries the raw token. Keep it in the connector’s credential field and share it with evaluators through a private password manager. Use a verified address that Anthropic’s cloud can reach on port 443. [Claude custom connector instructions](https://claude.com/docs/connectors/custom/add-unlisted)

## Run the demonstration

> Retrieve NovaDesk AI’s current Trust Passport. We want to upgrade to an INR 600,000 annual subscription, add our production CRM, share customer information, allow updates to CRM records and retain data for 365 days. Preserve the existing scope for everything else. Create a procurement change request with a stable idempotency key. Return its ID, clearance, policy findings and direct TrustGate review link. Submit it for human review.

Open the returned link while signed in as a reviewer. Inspect the Risk Diff, remove the restricted data and production integration, restore the permitted retention and spending, and choose an allowed internal knowledge-base integration. Save the revision, inspect the new evaluation, and record a human decision.

## Tool contract

| Tool | Purpose |
| --- | --- |
| `list_vendors` | Search the workspace using `search`, `limit` and `offset`. |
| `get_trust_passport` | Retrieve the current version, complete scope, validity dates and evidence requirements using `vendor_id`. |
| `submit_change_request` | Supply `request` with `vendor_id`, `base_version`, `title`, `description`, `proposed_scope`, and a stable `idempotency_key`. An optional `source_reference` identifies the originating business record. |
| `get_request_evaluation` | Retrieve the persisted revision and deterministic evaluation using `request_id`. |
| `get_clearance_status` | Retrieve clearance using exactly one of `vendor_id` or `request_id`. |

Each omitted scope field inherits its value from the selected passport version. An explicit list replaces the complete list, including when the supplied list is empty. Include existing allowed entries when adding a category or integration. Explicit null records an unknown value that requires clarification before approval. Annual spending uses integer minor currency units. For INR, ₹6,00,000 is `60000000` paise. A changed proposal needs a fresh idempotency key. Reusing a key with different input raises a conflict.

The credential grants workspace-bound read and proposal permissions. Human-only routes require a signed-in user and CSRF protection for mutations. Proposal data survives when the Claude chat closes.

An operator with database access can revoke the workspace connector using `python -m app.mcp.credentials revoke --workspace "WORKSPACE NAME"`. To issue a replacement, create a fresh high-entropy URL-safe token in a password manager and run `python -m app.mcp.credentials rotate --workspace "WORKSPACE NAME"`. Enter the token at the private prompt, update the deployment secret and update the credential stored by Claude. Rotation disables all earlier connector credentials for that workspace in the same transaction.

## Verify the deployed endpoint

From the `backend` directory with the project Python environment active, replace the example host with the deployed address and run the following. The verifier prompts privately for the credential or reads `MCP_CONNECTOR_TOKEN` from the environment.

```sh
python -m app.mcp.verify https://YOUR-DEPLOYED-HOST/mcp
```

The command negotiates MCP, checks the five registered tools and retrieves NovaDesk AI’s current passport. Add `--submit --title "Evaluator connection check" --idempotency-key evaluator-check-01` to save a 365-day retention proposal in the demo workspace. The command returns a JSON object with the saved ID and review URL.

Verify the same flow in Claude and record the resulting request ID, direct link and decision in the submission checklist. A protocol test exercises the SDK, while this separate check establishes that the actual Claude account can reach the host and submit a request. [Official Python SDK](https://pypi.org/project/mcp/2.3.0/)

## Connection problems

- **401 or 403**. Check the header name, credential validity, and whether the connector has read and submit scopes. Confirm the endpoint matches the deployed origin in `APP_BASE_URL`.
- **421**. Set `APP_BASE_URL` to the exact public origin and configure the hosting proxy to preserve its Host header.
- **Tool input error**. Read the current passport first. Use the listed enum values, integer paise, and the current base version.
