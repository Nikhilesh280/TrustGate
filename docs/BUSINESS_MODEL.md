# TrustGate business model

**Buyer.** A procurement owner or CTO at a 20–200 person company who signs vendor renewals and shares accountability with security and finance. The buyer needs to answer a specific question before approving additional spend or access. Does this use still fit the vendor's authorization and current evidence?

**Product.** The passport describes a vendor's approved access, purpose and spend. A proposed change produces a field-by-field diff and a deterministic policy result. A reviewer can correct it, record a decision and issue a new passport. Claude can take a request from conversational input to a saved proposal. The persistence, evidence lifecycle, authorization boundaries and decision history belong to TrustGate.

**Positioning.** Spreadsheets, procurement suites and enterprise GRC systems are alternative ways to track vendors. The proposed differentiation is a narrow, auditable renewal workflow with direct Claude intake and an API that other procurement software can read. Volopay is a potential integration opportunity. No integration or partnership has been established.

| Pricing hypothesis | Monthly price | Buyer and proposed packaging |
| --- | ---: | --- |
| Starter | ₹1,499 | Small procurement team with one vendor register |
| Growth | ₹3,999 | Growing review team with higher vendor volume and integrations |
| Enterprise | Custom | Customers requiring contractual controls, SSO and support |

Pricing and packaging are hypotheses for customer interviews. Billing and enterprise features are outside this release. The customer pays for its own Claude account. TrustGate has zero direct model inference cost. Operating costs include hosting, database capacity, backups, monitoring, reviewer support and future evidence storage.

**Economics.** Direct AI/LLM inference cost per customer is ₹0 because inference runs on the customer's own Claude plan. At early pilot scale, assume ₹3,000 per month for shared container and managed PostgreSQL infrastructure as a planning allowance (₹300 per workspace per month across 10 customers, declining toward ~₹100–₹150 per workspace as multi-tenant density grows), independent of provider quotes. Ten Starter accounts would produce ₹14,990 monthly recurring revenue, or ₹11,990 gross margin after this infrastructure allowance alone. Support, sales, salaries, taxes and future object storage for uploaded evidence files still have to be paid. Scaling decisions need measured cost per active workspace.

**First 100 customers.** Recruit 10 founder-led design partners through startup and procurement communities. Use live renewals to measure time from submission to a defensible decision. Seek 40 paying customers through virtual CISOs, security consultants and managed IT providers with repeat client needs. Pursue the next 50 through direct outreach and customer referrals. Track activation as the first reviewed proposal and retention as a second reviewed renewal.

**Targets.** The year-one aspiration is 25 paying workspaces. An assumed mix of 20 Starter and five Growth accounts yields ₹49,975 MRR. A year-three aspiration of 100 paying workspaces at a 70/30 mix yields ₹2,24,900 MRR. These scenarios assume full-price subscriptions and exclude churn, discounts and Enterprise deals. Validate willingness to pay, channel conversion and renewal volume before treating either scenario as a forecast.
