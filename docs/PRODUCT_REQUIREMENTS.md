# TrustGate release requirements

**Approve the scope. Verify the evidence.** A procurement reviewer needs to decide whether a vendor may process more data, gain broader permissions or receive a larger contract. An existing approval describes a specific engagement. TrustGate preserves that authorization and reviews each proposed expansion against it.

## Who uses the release

The target buyer is the security, procurement or finance lead at a business with roughly 20–200 employees. A reviewer maintains vendor records and makes decisions. A viewer can inspect the workspace. Claude interprets a procurement conversation outside the application and uses a workspace credential to submit a structured proposal.

## Acceptance criteria

| Workflow | Observable result |
| --- | --- |
| Vendor onboarding | A reviewer can create a vendor with a complete scope and a first passport. Missing mandatory evidence places operational clearance on hold. |
| Claude submission | Claude can retrieve a passport and persist a proposal against its current version using remote MCP. Stable retries return the same request. |
| Risk Diff | The reviewer sees previous and proposed values, changed fields, severity, explanations and resolutions calculated on the server. Integer paise preserve financial precision. |
| Human editing | Saving a revised proposal merges explicit changes, increments its revision and evaluates current policy. |
| Authorization | Blocking findings prevent approval. A reviewer can confirm permitted review findings, record a reason and approve the current revision. Rejection also requires a reason. |
| Evidence Guard | The service evaluates issue dates, expiry dates and human review status for mandatory evidence. Changing an evidence record returns it to pending review. |
| Operational record | Approval issues a new passport with evidence references. Previous versions, decisions, reviewed revisions and audit events remain available after logout or Claude disconnection. |
| Interface | The reviewer workspace uses a bright theme across navigation, forms and review screens. Actions have visual and audible feedback, a persistent mute preference and reduced-motion support. |
| Evaluator submission | Provide a verified HTTPS application, working Claude connector, private evaluator access, test results and a founder demonstration under five minutes. |

## Policy catalog

| Rule | Condition | Result |
| --- | --- | --- |
| TG-001 | Add sensitive customer, financial or employee data categories | Human review |
| TG-002 | Increase permissions along NONE → READ → WRITE → ADMIN | Human review |
| TG-003 | Request an integration outside internal storage or the internal knowledge base | Hold |
| TG-004 | Allow model training on company data | Hold |
| TG-005 | Retain data beyond 30 days | Hold |
| TG-006 | Increase annual spending above the base authorization | Financial review |
| TG-007 / TG-008 | Mandatory evidence lacks a current accepted record | Hold |
| TG-009 | Base passport expired | Renewal review |
| TG-010 | A proposed scope value is unknown | Hold |
| TG-011 | A newer passport supersedes the proposal’s base | Hold |
| TG-012 | All current checks pass | Eligible for human approval |

These are the release’s organizational policies. TrustGate reports procurement clearance. Enforcement in payment systems, independent evidence certification, inference services and external scanning fall outside this release. Public deployment and live Claude verification are tracked in [the submission checklist](SUBMISSION_CHECKLIST.md).
