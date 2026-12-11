export type User = { id: string; email: string; role: string; workspace: string }
export type WorkspaceUser = { id: string; email: string; role: string; is_active: boolean }
export type Scope = {
  data_categories: string[] | null
  permission: string | null
  integrations: string[] | null
  ai_training: boolean | null
  retention_days: number | null
  annual_spend_minor: number | null
  business_purpose: string | null
}
export type Vendor = {
  id: string
  name: string
  owner: string
  category: string
  description: string
  currency: string
  vendor_code: string
  passport_version: number
  expires_at: string
  clearance: string
  annual_spend_minor: number
}
export type Passport = {
  id: string
  version: number
  approved_scope: Scope
  approved_by: string
  approved_at: string
  expires_at: string
}
export type Finding = {
  field: keyof Scope | string
  approved: unknown
  proposed: unknown
  changed: boolean
  severity: string
  policy_code: string | null
  explanation: string
  resolution: string
}
export type Evaluation = {
  clearance: string
  changes: number
  blocking_count: number
  review_count: number
  diff: Finding[]
  findings: Finding[]
  additional_spend_minor: number
}
export type Change = {
  id: string
  request_code: string
  title: string
  description: string
  source: string
  vendor_name: string
  vendor_id: string
  created_at: string
  workflow_status: string
  revision: number
  base_version: number
  evaluation: Evaluation
  approved_scope: Scope
  proposed_scope: Scope
  decision: {
    decision: string
    request_revision: number
    created_at: string
    reason: string
  } | null
}
export type Evidence = {
  id: string
  vendor_id: string
  vendor_name: string
  title: string
  evidence_type: string
  reference: string
  issued_at: string
  expires_at: string
  status: string
  revision: number
  reviewed_by?: string
  mandatory?: boolean
}
export type Audit = {
  id: string
  action: string
  actor: string
  created_at: string
  detail: unknown
  entity_type: string
  entity_id: string
}
export type DashboardData = {
  active_vendors: number
  cleared_vendors: number
  pending_requests: number
  held_requests: number
  evidence_review: number
  open_spend_minor: number
  clearance_counts: Record<string, number>
  evidence_counts: Record<string, number>
  recent_requests: Change[]
  recent_audit: Audit[]
}
