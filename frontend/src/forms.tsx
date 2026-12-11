import { useId, useState, type FormEvent } from 'react'
import { Check, Eye, EyeOff, KeyRound, Save, Sparkles, UserPlus } from 'lucide-react'
import { useNavigate } from 'react-router-dom'
import { api, refresh, useData } from './api'
import { playFeedback } from './feedback'
import { ErrorBox, Loading, Modal, pretty, useAction } from './ui'
import type { Change, Evidence, Passport, Scope, Vendor } from './types'

export type PageProps = { reviewer: boolean; notify: (msg: string) => void }
type DialogProps = { onClose: () => void; notify: (msg: string) => void }
const initial: Scope = {
  data_categories: [],
  permission: 'NONE',
  integrations: [],
  ai_training: false,
  retention_days: 30,
  annual_spend_minor: 0,
  business_purpose: '',
}
const baselineDemoScope: Scope = {
  data_categories: ['INTERNAL_DOCUMENTS'],
  permission: 'READ',
  integrations: ['internal_storage'],
  ai_training: false,
  retention_days: 30,
  annual_spend_minor: 24000000,
  business_purpose: 'Internal document productivity',
}
const categories = ['INTERNAL_DOCUMENTS', 'CUSTOMER_PERSONAL', 'FINANCIAL', 'EMPLOYEE_SENSITIVE']
function ScopeFields({ value, onChange }: { value: Scope; onChange: (s: Scope) => void }) {
  const [integrations, setIntegrations] = useState(value.integrations?.join(', ') ?? '')
  const [amount, setAmount] = useState(
    value.annual_spend_minor === null ? '' : String(value.annual_spend_minor / 100),
  )
  const set = <K extends keyof Scope>(key: K, v: Scope[K]) => onChange({ ...value, [key]: v })
  return (
    <div className="scope-fields">
      <label>
        Business purpose
        <input
          maxLength={500}
          value={value.business_purpose ?? ''}
          onChange={(e) => set('business_purpose', e.target.value || null)}
          placeholder="Describe the permitted use"
        />
      </label>
      <fieldset>
        <legend>Data categories</legend>
        <div className="check-grid">
          {categories.map((c) => (
            <label className="check-label" key={c}>
              <input
                type="checkbox"
                checked={value.data_categories?.includes(c) || false}
                onChange={(e) =>
                  set(
                    'data_categories',
                    e.target.checked
                      ? [...(value.data_categories || []), c]
                      : (value.data_categories || []).filter((x) => x !== c),
                  )
                }
              />
              {pretty(c)}
            </label>
          ))}
        </div>
        <label className="check-label">
          <input
            type="checkbox"
            checked={value.data_categories === null}
            onChange={(e) => set('data_categories', e.target.checked ? null : [])}
          />
          Data access unknown
        </label>
      </fieldset>
      <div className="form-grid">
        <label>
          System permission
          <select
            value={value.permission || ''}
            onChange={(e) => set('permission', e.target.value || null)}
          >
            <option value="">Unknown</option>
            {['NONE', 'READ', 'WRITE', 'ADMIN'].map((v) => (
              <option key={v} value={v}>
                {pretty(v)}
              </option>
            ))}
          </select>
        </label>
        <label>
          AI training
          <select
            value={value.ai_training === null ? '' : String(value.ai_training)}
            onChange={(e) =>
              set('ai_training', e.target.value === '' ? null : e.target.value === 'true')
            }
          >
            <option value="">Unknown</option>
            <option value="false">Prohibited</option>
            <option value="true">Permitted</option>
          </select>
        </label>
      </div>
      <label>
        Integrations
        <input
          value={integrations}
          disabled={value.integrations === null}
          placeholder="internal_storage, internal_knowledge_base"
          maxLength={600}
          onChange={(e) => {
            setIntegrations(e.target.value)
            set(
              'integrations',
              e.target.value
                .split(',')
                .map((s) => s.trim())
                .filter(Boolean),
            )
          }}
        />
        <small>Separate integration identifiers with commas. An empty list means none.</small>
      </label>
      <label className="check-label">
        <input
          type="checkbox"
          checked={value.integrations === null}
          onChange={(e) =>
            set(
              'integrations',
              e.target.checked
                ? null
                : integrations
                    .split(',')
                    .map((s) => s.trim())
                    .filter(Boolean),
            )
          }
        />
        Integrations unknown
      </label>
      <div className="form-grid">
        <label>
          Retention (days)
          <input
            type="number"
            step="1"
            min="0"
            placeholder="Unknown"
            value={value.retention_days ?? ''}
            onChange={(e) =>
              set('retention_days', e.target.value === '' ? null : Number(e.target.value))
            }
          />
        </label>
        <label>
          Annual contract (INR)
          <input
            type="text"
            inputMode="decimal"
            pattern="[0-9]{1,13}([.][0-9]{1,2})?"
            title="Enter a rupee amount with up to two decimal places."
            placeholder="Unknown"
            value={amount}
            onChange={(e) => {
              const raw = e.target.value
              setAmount(raw)
              const [rupees, paise = ''] = raw.split('.')
              set(
                'annual_spend_minor',
                /^[0-9]{1,13}(\.[0-9]{0,2})?$/.test(raw)
                  ? Number(rupees) * 100 + Number(paise.padEnd(2, '0'))
                  : null,
              )
            }}
          />
        </label>
      </div>
    </div>
  )
}
export function VendorForm({ vendor, onClose, notify }: DialogProps & { vendor?: Vendor }) {
  const [scope, setScope] = useState<Scope>(initial),
    [scopeKey, setScopeKey] = useState(0),
    action = useAction(),
    navigate = useNavigate()
  function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault()
    const data = Object.fromEntries(new FormData(e.currentTarget))
    void action.run(async () => {
      const result = await api<Vendor>(
        vendor ? '/vendors/' + vendor.id : '/vendors',
        vendor ? 'PATCH' : 'POST',
        vendor ? data : { ...data, scope },
      )
      refresh()
      playFeedback('confirm')
      notify(vendor ? 'Vendor updated' : 'Vendor registered')
      onClose()
      if (!vendor) navigate('/vendors/' + result.id)
    })
  }
  return (
    <Modal title={vendor ? 'Edit vendor' : 'Register a vendor'} onClose={onClose}>
      <form className="form" onSubmit={submit}>
        <label>
          Vendor name
          <input name="name" required maxLength={120} defaultValue={vendor?.name} />
        </label>
        <div className="form-grid">
          <label>
            Category
            <input name="category" required maxLength={80} defaultValue={vendor?.category} />
          </label>
          <label>
            Owner
            <input name="owner" required maxLength={100} defaultValue={vendor?.owner} />
          </label>
        </div>
        <label>
          Service description
          <textarea name="description" maxLength={800} defaultValue={vendor?.description} />
        </label>
        {!vendor && (
          <>
            <div className="section-head-inline">
              <h3>Initial Trust Passport</h3>
              <button
                type="button"
                className="small-button"
                onClick={() => {
                  setScope(baselineDemoScope)
                  setScopeKey((k) => k + 1)
                }}
              >
                <Sparkles size={13} />
                Fill baseline SaaS scope
              </button>
            </div>
            <ScopeFields key={scopeKey} value={scope} onChange={setScope} />
          </>
        )}
        {action.error && <ErrorBox message={action.error} />}
        <button className="primary" disabled={action.busy}>
          <Save size={16} />
          {action.busy ? 'Saving…' : vendor ? 'Save vendor' : 'Register vendor'}
        </button>
      </form>
    </Modal>
  )
}
export function ChangeForm({
  vendors,
  change,
  onClose,
  notify,
}: DialogProps & { vendors?: Vendor[]; change?: Change }) {
  const [vendorId, setVendorId] = useState(change?.vendor_id || vendors?.[0]?.id || '')
  const passport = useData<Passport>('/vendors/' + vendorId + '/passport', !!vendorId && !change)
  return (
    <Modal title={change ? 'Edit proposed scope' : 'New change request'} onClose={onClose}>
      {!change && (
        <label className="standalone-label">
          Vendor
          <select value={vendorId} onChange={(e) => setVendorId(e.target.value)}>
            {vendors?.map((v) => (
              <option key={v.id} value={v.id}>
                {v.name}
              </option>
            ))}
          </select>
        </label>
      )}
      {change || passport.data ? (
        <ChangeEditor
          key={change?.id || vendorId + '-' + passport.data?.version}
          change={change}
          vendorId={vendorId}
          baseVersion={change?.base_version ?? passport.data!.version}
          scope={change?.proposed_scope ?? passport.data!.approved_scope}
          onClose={onClose}
          notify={notify}
        />
      ) : passport.error ? (
        <ErrorBox message={passport.error.message} retry={() => void passport.refetch()} />
      ) : (
        <Loading />
      )}
    </Modal>
  )
}
function ChangeEditor({
  change,
  vendorId,
  baseVersion,
  scope: starting,
  onClose,
  notify,
}: DialogProps & { change?: Change; vendorId: string; baseVersion: number; scope: Scope }) {
  const [scope, setScope] = useState(starting),
    action = useAction(),
    navigate = useNavigate()
  const submit = (e: FormEvent<HTMLFormElement>) => {
    e.preventDefault()
    const data = Object.fromEntries(new FormData(e.currentTarget))
    void action.run(async () => {
      const result = await api<Change>(
        change ? '/requests/' + change.id : '/requests',
        change ? 'PATCH' : 'POST',
        {
          ...data,
          proposed_scope: scope,
          ...(change
            ? { revision: change.revision }
            : { vendor_id: vendorId, base_version: baseVersion }),
        },
      )
      refresh()
      playFeedback('confirm')
      notify(change ? 'Scope saved and reevaluated' : 'Change request submitted')
      onClose()
      if (!change) navigate('/requests/' + result.id)
    })
  }
  return (
    <form className="form" onSubmit={submit}>
      <label>
        Request title
        <input name="title" required maxLength={150} defaultValue={change?.title} />
      </label>
      <label>
        Business justification
        <textarea name="description" required maxLength={1800} defaultValue={change?.description} />
      </label>
      <h3>Proposed scope</h3>
      <ScopeFields value={scope} onChange={setScope} />
      {action.error && <ErrorBox message={action.error} />}
      <button disabled={action.busy} className="primary">
        <Check size={16} />
        {action.busy ? 'Saving…' : change ? 'Save and reevaluate' : 'Submit for review'}
      </button>
    </form>
  )
}
export function EvidenceForm({
  row,
  vendors,
  onClose,
  notify,
}: DialogProps & { row?: Evidence; vendors: Vendor[] }) {
  const action = useAction()
  function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault()
    const form = new FormData(e.currentTarget)
    const vendorId = form.get('vendor_id')
    form.delete('vendor_id')
    void action.run(async () => {
      await api(
        row ? '/evidence/' + row.id : '/vendors/' + vendorId + '/evidence',
        row ? 'PATCH' : 'POST',
        { ...Object.fromEntries(form), ...(row ? { revision: row.revision } : {}) },
      )
      refresh()
      playFeedback('confirm')
      notify('Evidence metadata saved')
      onClose()
    })
  }
  return (
    <Modal title={row ? 'Edit evidence' : 'Add evidence'} onClose={onClose}>
      <form className="form" onSubmit={submit}>
        {!row && (
          <label>
            Vendor
            <select name="vendor_id" required>
              {vendors.map((v) => (
                <option key={v.id} value={v.id}>
                  {v.name}
                </option>
              ))}
            </select>
          </label>
        )}
        <label>
          Document title
          <input name="title" required defaultValue={row?.title} />
        </label>
        <label>
          Required control
          <select
            name="evidence_type"
            required
            defaultValue={row?.evidence_type || 'DATA_PROCESSING_AGREEMENT'}
          >
            {[
              'DATA_PROCESSING_AGREEMENT',
              'ACCESS_CONTROL',
              'ISO_27001',
              'SOC_2',
              'PEN_TEST',
              'RETENTION_POLICY',
            ].map((s) => (
              <option key={s} value={s}>
                {pretty(s)}
              </option>
            ))}
          </select>
        </label>
        <label>
          Document reference
          <input
            name="reference"
            required
            defaultValue={row?.reference}
            placeholder="Document identifier or internal reference"
          />
        </label>
        <div className="form-grid">
          <label>
            Issue date
            <input
              name="issued_at"
              type="date"
              required
              defaultValue={row?.issued_at?.slice(0, 10)}
            />
          </label>
          <label>
            Review deadline
            <input
              name="expires_at"
              type="date"
              required
              defaultValue={row?.expires_at?.slice(0, 10)}
            />
          </label>
        </div>
        {action.error && <ErrorBox message={action.error} />}
        <button disabled={action.busy} className="primary">
          Save evidence
        </button>
      </form>
    </Modal>
  )
}
export function EvidenceReview({ row, onClose, notify }: DialogProps & { row: Evidence }) {
  const action = useAction()
  function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault()
    const fields = Object.fromEntries(new FormData(e.currentTarget))
    void action.run(async () => {
      await api('/evidence/' + row.id + '/review', 'POST', { ...fields, revision: row.revision })
      refresh()
      playFeedback('confirm')
      notify('Evidence review recorded')
      onClose()
    })
  }
  return (
    <Modal title="Review evidence" onClose={onClose}>
      <p>
        <strong>{row.title}</strong>
        <br />
        {row.reference}
      </p>
      <form className="form" onSubmit={submit}>
        <label>
          Decision
          <select name="status">
            <option value="ACCEPTED">Accept evidence</option>
            <option value="REJECTED">Reject evidence</option>
          </select>
        </label>
        <label>
          Review reason
          <textarea name="reason" required maxLength={1000} />
        </label>
        {action.error && <ErrorBox message={action.error} />}
        <button className="primary" disabled={action.busy}>
          Record evidence review
        </button>
      </form>
    </Modal>
  )
}
export function ChangePasswordForm({ onClose, notify }: DialogProps) {
  const action = useAction(),
    currentId = useId(),
    nextId = useId(),
    [showCurrent, setShowCurrent] = useState(false),
    [showNext, setShowNext] = useState(false),
    [mismatch, setMismatch] = useState('')
  function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault()
    setMismatch('')
    const data = new FormData(e.currentTarget)
    const current_password = String(data.get('current_password') || '')
    const new_password = String(data.get('new_password') || '')
    const confirm_password = String(data.get('confirm_password') || '')
    if (new_password !== confirm_password) {
      setMismatch('New passwords do not match.')
      return
    }
    void action.run(async () => {
      await api('/auth/change-password', 'POST', { current_password, new_password })
      playFeedback('confirm')
      notify('Password updated')
      onClose()
    })
  }
  return (
    <Modal title="Change password" onClose={onClose}>
      <form className="form" onSubmit={submit}>
        <div className="field">
          <label htmlFor={currentId}>Current password</label>
          <div className="password-input">
            <input
              id={currentId}
              type={showCurrent ? 'text' : 'password'}
              name="current_password"
              autoComplete="current-password"
              required
              maxLength={512}
            />
            <button
              type="button"
              className="password-eye"
              aria-label={showCurrent ? 'Hide current password' : 'Show current password'}
              onClick={() => setShowCurrent(!showCurrent)}
            >
              {showCurrent ? <EyeOff size={17} /> : <Eye size={17} />}
            </button>
          </div>
        </div>
        <div className="field">
          <label htmlFor={nextId}>New password</label>
          <div className="password-input">
            <input
              id={nextId}
              type={showNext ? 'text' : 'password'}
              name="new_password"
              autoComplete="new-password"
              placeholder="At least 12 characters"
              required
              minLength={12}
              maxLength={512}
            />
            <button
              type="button"
              className="password-eye"
              aria-label={showNext ? 'Hide new password' : 'Show new password'}
              onClick={() => setShowNext(!showNext)}
            >
              {showNext ? <EyeOff size={17} /> : <Eye size={17} />}
            </button>
          </div>
        </div>
        <label>
          Confirm new password
          <input
            type={showNext ? 'text' : 'password'}
            name="confirm_password"
            autoComplete="new-password"
            required
            minLength={12}
            maxLength={512}
          />
        </label>
        {(mismatch || action.error) && <ErrorBox message={mismatch || action.error} />}
        <button className="primary" disabled={action.busy}>
          <KeyRound size={16} />
          {action.busy ? 'Updating…' : 'Update password'}
        </button>
      </form>
    </Modal>
  )
}
export function AddUserForm({ onClose, notify }: DialogProps) {
  const action = useAction(),
    pwdId = useId(),
    [visible, setVisible] = useState(false)
  function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault()
    const data = Object.fromEntries(new FormData(e.currentTarget))
    void action.run(async () => {
      await api('/users', 'POST', data)
      refresh()
      playFeedback('confirm')
      notify('Workspace member added')
      onClose()
    })
  }
  return (
    <Modal title="Add workspace member" onClose={onClose}>
      <form className="form" onSubmit={submit}>
        <label>
          Work email address
          <input
            type="email"
            name="email"
            required
            maxLength={240}
            placeholder="teammate@company.com"
          />
        </label>
        <label>
          Role
          <select name="role" defaultValue="REVIEWER">
            <option value="REVIEWER">Reviewer (manage vendors, evidence & approvals)</option>
            <option value="VIEWER">Viewer (read-only workspace access)</option>
          </select>
        </label>
        <div className="field">
          <label htmlFor={pwdId}>Initial password</label>
          <div className="password-input">
            <input
              id={pwdId}
              type={visible ? 'text' : 'password'}
              name="password"
              required
              minLength={12}
              maxLength={512}
              placeholder="At least 12 characters"
            />
            <button
              type="button"
              className="password-eye"
              aria-label={visible ? 'Hide initial password' : 'Show initial password'}
              onClick={() => setVisible(!visible)}
            >
              {visible ? <EyeOff size={17} /> : <Eye size={17} />}
            </button>
          </div>
          <small>
            Share these credentials privately. The user can change their password after signing in.
          </small>
        </div>
        {action.error && <ErrorBox message={action.error} />}
        <button className="primary" disabled={action.busy}>
          <UserPlus size={16} />
          {action.busy ? 'Adding…' : 'Add workspace member'}
        </button>
      </form>
    </Modal>
  )
}
