import { useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import {
  Activity,
  ArrowRight,
  ArrowUpRight,
  Building2,
  Cable,
  Check,
  ClipboardCheck,
  Clock3,
  Copy,
  Download,
  FileBadge,
  FileText,
  FolderCheck,
  KeyRound,
  Landmark,
  ListFilter,
  Pencil,
  Plus,
  Search,
  ShieldAlert,
  ShieldCheck,
  SquareTerminal,
  UserPlus,
  Users,
  Wallet,
} from 'lucide-react'
import { api, refresh, useData } from './api'
import { playFeedback } from './feedback'
import {
  Avatar,
  Badge,
  date,
  display,
  downloadCsv,
  Empty,
  ErrorBox,
  Loading,
  money,
  PageTitle,
  Panel,
  plural,
  pretty,
  scopeNames,
  SourceBadge,
  Timeline,
  useAction,
} from './ui'
import {
  AddUserForm,
  ChangeForm,
  ChangePasswordForm,
  EvidenceForm,
  EvidenceReview,
  VendorForm,
  type PageProps,
} from './forms'
import type {
  Audit,
  Change,
  DashboardData,
  Evidence,
  Passport,
  User,
  Vendor,
  WorkspaceUser,
} from './types'

function SearchBox({
  value,
  onChange,
  placeholder,
}: {
  value: string
  onChange: (s: string) => void
  placeholder: string
}) {
  return (
    <label className="search">
      <Search size={16} />
      <input
        type="search"
        aria-label={placeholder}
        value={value}
        onChange={(e) => onChange(e.target.value)}
        placeholder={placeholder}
      />
    </label>
  )
}

function RequestTable({ rows }: { rows: Change[] }) {
  if (!rows.length) return <Empty>No matching requests.</Empty>
  return (
    <div className="table-scroll">
      <table>
        <thead>
          <tr>
            <th>Change request</th>
            <th>Vendor / source</th>
            <th>Clearance</th>
            <th>Review status</th>
            <th>Received</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((r) => (
            <tr key={r.id}>
              <td>
                <Link className="cell-link" to={'/requests/' + r.id}>
                  {r.title}
                  <ArrowUpRight size={13} />
                </Link>
                <small>
                  {r.request_code} · {plural(r.evaluation?.changes ?? 0, 'change')} ·{' '}
                  {r.evaluation?.blocking_count ?? 0} blocking
                </small>
              </td>
              <td>
                <span className="vendor-source-cell">
                  <strong>{r.vendor_name}</strong>
                  <SourceBadge source={r.source} />
                </span>
              </td>
              <td>
                <Badge value={r.evaluation?.clearance} />
              </td>
              <td>{pretty(r.workflow_status)}</td>
              <td>{date(r.created_at)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

function Distribution({ counts }: { counts: Record<string, number> }) {
  const rows = Object.entries(counts).filter(([, n]) => n > 0),
    total = rows.reduce((s, [, v]) => s + v, 0)
  const color = (s: string) =>
    s === 'CLEARED'
      ? '#087458'
      : s === 'HOLD'
        ? '#e79676'
        : s === 'REVIEW_REQUIRED'
          ? '#ecbf57'
          : '#86aab0'
  let offset = 0
  return (
    <div className="distribution">
      <svg
        viewBox="0 0 110 110"
        role="img"
        aria-label={'Clearance distribution across ' + total + ' vendors'}
      >
        <circle cx="55" cy="55" r="42" fill="none" stroke="#edf1ed" strokeWidth="12" />
        {rows.map(([s, n]) => {
          const size = (n / total) * 100,
            start = offset
          offset += size
          return (
            <circle
              key={s}
              className="donut-segment"
              cx="55"
              cy="55"
              r="42"
              fill="none"
              pathLength="100"
              stroke={color(s)}
              strokeWidth="12"
              strokeDasharray={size + ' ' + (100 - size)}
              strokeDashoffset={-start}
              transform="rotate(-90 55 55)"
            />
          )
        })}
        <text x="55" y="56" textAnchor="middle" className="chart-count">
          {total}
        </text>
        <text x="55" y="70" textAnchor="middle" className="chart-sub">
          VENDORS
        </text>
      </svg>
      <ul>
        {rows.map(([s, n]) => (
          <li key={s}>
            <span>
              <i className={'dot dot-' + s} />
              {pretty(s)}
            </span>
            <strong>{n}</strong>
          </li>
        ))}
      </ul>
    </div>
  )
}

export function Dashboard() {
  const q = useData<DashboardData>('/dashboard/summary')
  if (q.error) return <ErrorBox message={q.error.message} retry={() => void q.refetch()} />
  if (!q.data) return <Loading />
  const d = q.data
  const metrics = [
    {
      text: 'Active vendors',
      value: d.active_vendors,
      icon: Building2,
      tone: 'mint',
      link: '/vendors',
    },
    {
      text: 'Pending requests',
      value: d.pending_requests,
      icon: Clock3,
      tone: 'lemon',
      link: '/requests',
    },
    {
      text: 'Requests on hold',
      value: d.held_requests,
      icon: ShieldAlert,
      tone: 'peach',
      link: '/requests?clearance=HOLD',
    },
    {
      text: 'Evidence to review',
      value: d.evidence_review,
      icon: FolderCheck,
      tone: 'blue',
      link: '/evidence',
    },
  ]
  return (
    <>
      <PageTitle
        section="Control room"
        title="Workspace overview"
        description="Vendor authorizations, scope changes and evidence at a glance."
        action={
          <Link className="primary" to="/requests">
            Open review queue
            <ArrowRight size={16} />
          </Link>
        }
      />
      <div className="metric-grid">
        {metrics.map(({ text, value, icon: Icon, tone, link }) => (
          <Link key={text} to={link} className="metric">
            <div>
              <span className={'icon-tile ' + tone}>
                <Icon size={19} />
              </span>
              <ArrowUpRight size={16} />
            </div>
            <strong>{value}</strong>
            <span>{text}</span>
          </Link>
        ))}
      </div>
      <div className="overview-grid">
        <Panel title="Portfolio clearance" icon={<ShieldCheck size={18} />}>
          <Distribution counts={d.clearance_counts} />
          <div className="panel-note">
            <Check size={15} />
            {d.cleared_vendors} of {d.active_vendors} vendors currently cleared
          </div>
        </Panel>
        <section className="exposure">
          <div className="exposure-grid" />
          <div className="exposure-content">
            <span className="overline">
              <Wallet size={16} /> Financial exposure
            </span>
            <h2>{money(d.open_spend_minor)}</h2>
            <p>Annual contract value associated with open reviews</p>
            <Link className="text-link" to="/requests">
              Inspect requests
              <ArrowRight size={14} />
            </Link>
          </div>
          <div className="exposure-arches" aria-hidden="true">
            <i />
            <i />
            <i />
          </div>
        </section>
      </div>
      <Panel
        title="Recent change requests"
        icon={<ClipboardCheck size={18} />}
        link={{ to: '/requests', text: 'View queue' }}
      >
        <RequestTable rows={d.recent_requests} />
      </Panel>
      <div className="overview-grid">
        <Panel
          title="Evidence validity"
          icon={<FileBadge size={18} />}
          link={{ to: '/evidence', text: 'View evidence' }}
        >
          <div className="evidence-counts">
            {Object.entries(d.evidence_counts).map(([s, n]) => (
              <div key={s}>
                <Badge value={s} />
                <strong>{n}</strong>
              </div>
            ))}
            {!Object.keys(d.evidence_counts).length && <Empty>No evidence records.</Empty>}
          </div>
        </Panel>
        <Panel
          title="Recent activity"
          icon={<Activity size={18} />}
          link={{ to: '/audit', text: 'Full history' }}
        >
          <Timeline rows={d.recent_audit.slice(0, 4)} />
        </Panel>
      </div>
    </>
  )
}

export function Registry({ reviewer, notify }: PageProps) {
  const q = useData<Vendor[]>('/vendors'),
    [search, setSearch] = useState(''),
    [filter, setFilter] = useState(''),
    [category, setCategory] = useState(''),
    [open, setOpen] = useState(false)
  const rows = q.data?.filter(
    (v) =>
      (!filter || v.clearance === filter) &&
      (!category || v.category === category) &&
      [v.name, v.category, v.owner, v.vendor_code]
        .join(' ')
        .toLowerCase()
        .includes(search.toLowerCase()),
  )
  const exportVendors = () => {
    if (!rows?.length) return
    downloadCsv(
      'trustgate-vendors.csv',
      [
        'Code',
        'Vendor',
        'Category',
        'Owner',
        'Clearance',
        'Passport version',
        'Annual spend (INR)',
        'Expires',
      ],
      rows.map((v) => [
        v.vendor_code,
        v.name,
        v.category,
        v.owner,
        v.clearance,
        `v${v.passport_version}`,
        (v.annual_spend_minor / 100).toFixed(2),
        v.expires_at,
      ]),
    )
    playFeedback('copy')
    notify('Vendor registry exported')
  }
  return (
    <>
      <PageTitle
        section="Vendor management"
        title="Vendor registry"
        description="Inspect the approved boundaries for each vendor."
        action={
          <div className="actions">
            {!!rows?.length && (
              <button className="secondary" data-sound="copy" onClick={exportVendors}>
                <Download size={15} />
                Export CSV
              </button>
            )}
            {reviewer && (
              <button className="primary" onClick={() => setOpen(true)}>
                <Plus size={16} />
                Register vendor
              </button>
            )}
          </div>
        }
      />
      <section className="panel">
        <div className="toolbar">
          <SearchBox value={search} onChange={setSearch} placeholder="Search vendors" />
          <div className="toolbar-filters">
            <label className="filter">
              <ListFilter size={15} />
              <select
                aria-label="Filter vendors by category"
                value={category}
                onChange={(e) => setCategory(e.target.value)}
              >
                <option value="">All categories</option>
                {Array.from(new Set(q.data?.map((v) => v.category))).map((c) => (
                  <option key={c} value={c}>
                    {c}
                  </option>
                ))}
              </select>
            </label>
            <label className="filter">
              <ListFilter size={15} />
              <select
                aria-label="Filter vendors by clearance"
                value={filter}
                onChange={(e) => setFilter(e.target.value)}
              >
                <option value="">All clearances</option>
                {Array.from(new Set(q.data?.map((v) => v.clearance))).map((s) => (
                  <option key={s} value={s}>
                    {pretty(s)}
                  </option>
                ))}
              </select>
            </label>
          </div>
        </div>
        {q.error ? (
          <ErrorBox message={q.error.message} retry={() => void q.refetch()} />
        ) : !rows ? (
          <Loading />
        ) : !rows.length ? (
          <Empty>No vendors match your search.</Empty>
        ) : (
          <div className="table-scroll">
            <table>
              <thead>
                <tr>
                  <th>Vendor</th>
                  <th>Clearance</th>
                  <th>Trust Passport</th>
                  <th>Annual contract</th>
                  <th>Expires</th>
                </tr>
              </thead>
              <tbody>
                {rows.map((v) => (
                  <tr key={v.id}>
                    <td>
                      <Link className="identity" to={'/vendors/' + v.id}>
                        <Avatar name={v.name} />
                        <span>
                          <strong>{v.name}</strong>
                          <small>
                            {v.category} · {v.owner}
                          </small>
                        </span>
                      </Link>
                    </td>
                    <td>
                      <Badge value={v.clearance} />
                    </td>
                    <td>Version {v.passport_version}</td>
                    <td>{money(v.annual_spend_minor)}</td>
                    <td>{date(v.expires_at)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
      {open && <VendorForm notify={notify} onClose={() => setOpen(false)} />}
    </>
  )
}

export function VendorPage({ reviewer, notify }: PageProps) {
  const { id } = useParams(),
    q = useData<Vendor>('/vendors/' + id),
    passports = useData<Passport[]>('/vendors/' + id + '/passports'),
    requests = useData<Change[]>('/requests?vendor_id=' + id),
    evidence = useData<Evidence[]>('/vendors/' + id + '/evidence')
  const [version, setVersion] = useState(''),
    [edit, setEdit] = useState(false)
  if (q.error) return <ErrorBox message={q.error.message} retry={() => void q.refetch()} />
  if (!q.data) return <Loading />
  const v = q.data,
    versions = [...(passports.data || [])].sort((a, b) => b.version - a.version),
    p = versions.find((x) => String(x.version) === version) || versions[0]
  return (
    <>
      <PageTitle
        section={v.vendor_code}
        title={v.name}
        description={v.description}
        action={
          reviewer && (
            <button className="secondary" onClick={() => setEdit(true)}>
              <Pencil size={15} />
              Edit vendor
            </button>
          )
        }
      />
      <div className="facts">
        <div>
          <small>Current clearance</small>
          <Badge value={v.clearance} />
        </div>
        <div>
          <small>Vendor owner</small>
          <strong>{v.owner}</strong>
        </div>
        <div>
          <small>Category</small>
          <strong>{v.category}</strong>
        </div>
        <div>
          <small>Annual authorization</small>
          <strong>{money(v.annual_spend_minor)}</strong>
        </div>
      </div>
      <Panel title="Trust Passport" icon={<ShieldCheck size={18} />}>
        <div className="section-pad">
          {passports.error ? (
            <ErrorBox message={passports.error.message} retry={() => void passports.refetch()} />
          ) : !p ? (
            <Loading />
          ) : (
            <>
              <div className="passport-top">
                <label>
                  Passport history
                  <select value={p.version} onChange={(e) => setVersion(e.target.value)}>
                    {versions.map((x) => (
                      <option key={x.id} value={x.version}>
                        Version {x.version}
                        {x.version === v.passport_version ? ' · Current' : ''}
                      </option>
                    ))}
                  </select>
                </label>
                <p>
                  Approved {date(p.approved_at)} by {p.approved_by}
                  <br />
                  Expires {date(p.expires_at)}
                </p>
              </div>
              <dl className="scope-list">
                {Object.entries(p.approved_scope).map(([k, val]) => (
                  <div key={k}>
                    <dt>{scopeNames[k] || pretty(k)}</dt>
                    <dd>{display(k, val)}</dd>
                  </div>
                ))}
              </dl>
            </>
          )}
        </div>
      </Panel>
      <Panel
        title="Supporting evidence"
        icon={<FolderCheck size={18} />}
        link={{ to: '/evidence', text: 'Evidence Guard' }}
      >
        {evidence.error ? (
          <ErrorBox message={evidence.error.message} retry={() => void evidence.refetch()} />
        ) : !evidence.data ? (
          <Loading />
        ) : evidence.data.length ? (
          <div className="section-pad evidence-counts">
            {evidence.data.map((e) => (
              <div key={e.id}>
                <span>
                  <strong>{e.title}</strong>
                  <small>
                    {e.mandatory ? 'Mandatory · ' : ''}Review deadline {date(e.expires_at)}
                  </small>
                </span>
                <Badge value={e.status} />
              </div>
            ))}
          </div>
        ) : (
          <Empty>No evidence recorded.</Empty>
        )}
      </Panel>
      <Panel title="Change request history" icon={<ClipboardCheck size={18} />}>
        {requests.error ? (
          <ErrorBox message={requests.error.message} retry={() => void requests.refetch()} />
        ) : requests.data ? (
          <RequestTable rows={requests.data.filter((r) => r.vendor_id === id)} />
        ) : (
          <Loading />
        )}
      </Panel>
      {edit && <VendorForm vendor={v} notify={notify} onClose={() => setEdit(false)} />}
    </>
  )
}

export function Queue({ reviewer, notify }: PageProps) {
  const q = useData<Change[]>('/requests'),
    vendors = useData<Vendor[]>('/vendors', reviewer),
    [search, setSearch] = useState(''),
    [filter, setFilter] = useState(new URLSearchParams(location.search).get('clearance') || ''),
    [open, setOpen] = useState(false)
  const rows = q.data?.filter(
    (r) =>
      (!filter || r.workflow_status === filter || r.evaluation?.clearance === filter) &&
      [r.title, r.vendor_name, r.request_code, r.source]
        .join(' ')
        .toLowerCase()
        .includes(search.toLowerCase()),
  )
  return (
    <>
      <PageTitle
        section="Human authorization"
        title="Review queue"
        description="Review proposed changes against each vendor’s approved scope."
        action={
          reviewer && (
            <button
              disabled={!vendors.data?.length}
              className="primary"
              onClick={() => setOpen(true)}
            >
              <Plus size={16} />
              New request
            </button>
          )
        }
      />
      {vendors.error && (
        <ErrorBox message={vendors.error.message} retry={() => void vendors.refetch()} />
      )}
      <section className="panel">
        <div className="toolbar">
          <SearchBox value={search} onChange={setSearch} placeholder="Search requests" />
          <label className="filter">
            <ListFilter size={15} />
            <select
              aria-label="Filter requests"
              value={filter}
              onChange={(e) => setFilter(e.target.value)}
            >
              <option value="">All requests</option>
              {['PENDING_REVIEW', 'HOLD', 'REVIEW_REQUIRED', 'APPROVED', 'REJECTED'].map((s) => (
                <option value={s} key={s}>
                  {pretty(s)}
                </option>
              ))}
            </select>
          </label>
        </div>
        {q.error ? (
          <ErrorBox message={q.error.message} retry={() => void q.refetch()} />
        ) : rows ? (
          <RequestTable rows={rows} />
        ) : (
          <Loading />
        )}
      </section>
      {open && <ChangeForm vendors={vendors.data} notify={notify} onClose={() => setOpen(false)} />}
    </>
  )
}

export function EvidencePage({ reviewer, notify }: PageProps) {
  const q = useData<Evidence[]>('/evidence'),
    vendors = useData<Vendor[]>('/vendors'),
    [search, setSearch] = useState(''),
    [statusFilter, setStatusFilter] = useState(''),
    [mode, setMode] = useState(''),
    [selected, setSelected] = useState<Evidence>()
  const rows = q.data?.filter(
    (e) =>
      (!statusFilter || e.status === statusFilter) &&
      [e.title, e.vendor_name, e.status, e.evidence_type, e.reference]
        .join(' ')
        .toLowerCase()
        .includes(search.toLowerCase()),
  )
  return (
    <>
      <PageTitle
        section="Evidence management"
        title="Evidence Guard"
        description="Review document references, acceptance decisions and renewal dates."
        action={
          reviewer && (
            <button
              disabled={!vendors.data?.length}
              className="primary"
              onClick={() => {
                setSelected(undefined)
                setMode('edit')
              }}
            >
              <Plus size={16} />
              Add evidence
            </button>
          )
        }
      />
      {vendors.error && (
        <ErrorBox message={vendors.error.message} retry={() => void vendors.refetch()} />
      )}
      <section className="panel">
        <div className="toolbar">
          <SearchBox value={search} onChange={setSearch} placeholder="Search evidence" />
          <label className="filter">
            <ListFilter size={15} />
            <select
              aria-label="Filter evidence by status"
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
            >
              <option value="">All statuses</option>
              {['ACCEPTED', 'PENDING_REVIEW', 'EXPIRED', 'REJECTED'].map((s) => (
                <option key={s} value={s}>
                  {pretty(s)}
                </option>
              ))}
            </select>
          </label>
        </div>
        {q.error ? (
          <ErrorBox message={q.error.message} retry={() => void q.refetch()} />
        ) : !rows ? (
          <Loading />
        ) : !rows.length ? (
          <Empty>No matching evidence.</Empty>
        ) : (
          <div className="table-scroll">
            <table>
              <thead>
                <tr>
                  <th>Evidence / control</th>
                  <th>Vendor</th>
                  <th>Status</th>
                  <th>Review deadline</th>
                  <th>Reviewer</th>
                  {reviewer && <th>Actions</th>}
                </tr>
              </thead>
              <tbody>
                {rows.map((e) => (
                  <tr key={e.id}>
                    <td>
                      <strong>{e.title}</strong>
                      <small>
                        {pretty(e.evidence_type)} · {e.reference}
                      </small>
                    </td>
                    <td>
                      <Link className="cell-link" to={'/vendors/' + e.vendor_id}>
                        {e.vendor_name}
                      </Link>
                      <small>
                        {pretty(vendors.data?.find((v) => v.id === e.vendor_id)?.clearance)}
                      </small>
                    </td>
                    <td>
                      <Badge value={e.status} />
                    </td>
                    <td>
                      {date(e.expires_at)}
                      <small>Issued {date(e.issued_at)}</small>
                    </td>
                    <td>{e.reviewed_by || '—'}</td>
                    {reviewer && (
                      <td>
                        <div className="actions">
                          <button
                            className="small-button"
                            onClick={() => {
                              setSelected(e)
                              setMode('review')
                            }}
                          >
                            Review
                          </button>
                          <button
                            className="icon-button"
                            aria-label={'Edit ' + e.title}
                            onClick={() => {
                              setSelected(e)
                              setMode('edit')
                            }}
                          >
                            <Pencil size={15} />
                          </button>
                        </div>
                      </td>
                    )}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
      {mode === 'edit' && (
        <EvidenceForm
          row={selected}
          vendors={vendors.data || []}
          notify={notify}
          onClose={() => setMode('')}
        />
      )}{' '}
      {mode === 'review' && selected && (
        <EvidenceReview row={selected} notify={notify} onClose={() => setMode('')} />
      )}
    </>
  )
}

export function AuditPage({ notify }: { notify: PageProps['notify'] }) {
  const q = useData<Audit[]>('/audit'),
    [search, setSearch] = useState(''),
    [entityFilter, setEntityFilter] = useState('')
  const rows = q.data?.filter(
    (a) =>
      (!entityFilter || a.entity_type === entityFilter) &&
      [a.action, a.actor, a.entity_type, a.entity_id, String(a.detail || '')]
        .join(' ')
        .toLowerCase()
        .includes(search.toLowerCase()),
  )
  const exportAudit = () => {
    if (!rows?.length) return
    downloadCsv(
      'trustgate-audit.csv',
      ['Timestamp', 'Action', 'Actor', 'Entity type', 'Entity ID', 'Detail'],
      rows.map((a) => [a.created_at, a.action, a.actor, a.entity_type, a.entity_id, a.detail]),
    )
    playFeedback('copy')
    notify('Audit history exported')
  }
  return (
    <>
      <PageTitle
        section="Workspace records"
        title="Audit history"
        description="Recorded decisions and changes across the workspace."
        action={
          !!rows?.length && (
            <button className="secondary" data-sound="copy" onClick={exportAudit}>
              <Download size={15} />
              Export CSV
            </button>
          )
        }
      />
      <section className="panel">
        <div className="toolbar">
          <SearchBox value={search} onChange={setSearch} placeholder="Search activity" />
          <label className="filter">
            <ListFilter size={15} />
            <select
              aria-label="Filter audit events by entity"
              value={entityFilter}
              onChange={(e) => setEntityFilter(e.target.value)}
            >
              <option value="">All entities</option>
              {['request', 'vendor', 'evidence', 'user'].map((t) => (
                <option key={t} value={t}>
                  {pretty(t)}
                </option>
              ))}
            </select>
          </label>
        </div>
        {q.error ? (
          <ErrorBox message={q.error.message} retry={() => void q.refetch()} />
        ) : rows ? (
          <Timeline rows={rows} />
        ) : (
          <Loading />
        )}
      </section>
    </>
  )
}

export const demoPrompt =
  "We are planning to upgrade NovaDesk AI from its current document productivity subscription to a ₹6,00,000 annual subscription. Our marketing team wants to integrate the vendor with our production CRM, provide access to customer information and allow the vendor to update CRM records. The proposed data-retention period is 365 days.\n\nRetrieve NovaDesk AI's current Trust Passport using the TrustGate connector. Create a procurement change request containing the proposed scope and compare it with the existing authorization. Preserve any information that is not explicitly changed according to TrustGate's documented scope semantics.\n\nDo not approve the request. Submit it for human security review and return the request ID, detected policy issues, clearance status and direct TrustGate application link."

export function ConnectPage({ notify }: { notify: PageProps['notify'] }) {
  const endpoint = window.location.origin + '/mcp',
    [error, setError] = useState('')
  async function copy(value: string) {
    try {
      await navigator.clipboard.writeText(value)
      setError('')
      playFeedback('copy')
      notify('Copied to clipboard')
    } catch {
      setError('Clipboard access is unavailable. Select the text and copy it manually.')
    }
  }
  return (
    <>
      <PageTitle
        section="Integration"
        title="MCP Connect"
        description="Let Claude submit structured proposals to this workspace for human review."
      />
      <Panel title="Connect Claude" icon={<Cable size={18} />}>
        <div className="section-pad">
          <label className="standalone-label">
            Remote endpoint
            <div className="copy-input">
              <input readOnly value={endpoint} />
              <button className="secondary" data-sound="copy" onClick={() => void copy(endpoint)}>
                <Copy size={15} />
                Copy
              </button>
            </div>
          </label>
          <ol className="instructions">
            <li>In Claude, open Connectors and choose Add custom connector.</li>
            <li>
              Enter the public HTTPS endpoint above. Choose API key or Request headers and supply
              the <code>x-api-key</code> header (or <code>Authorization: Bearer</code>) with the
              connector credential.
            </li>
            <li>
              Enter the workspace connector credential shared privately by the owner, then connect
              and confirm tool access.
            </li>
          </ol>
          <a
            className="text-link"
            href="https://claude.com/docs/connectors/custom/add-unlisted"
            target="_blank"
            rel="noreferrer"
          >
            Claude connector instructions
            <ArrowUpRight size={14} />
          </a>
        </div>
      </Panel>
      <div className="overview-grid">
        <Panel title="Available tools" icon={<SquareTerminal size={18} />}>
          <ul className="tool-list">
            {[
              ['list_vendors', 'Find permitted vendors'],
              ['get_trust_passport', 'Read current authorization'],
              ['submit_change_request', 'Submit a proposal'],
              ['get_request_evaluation', 'Inspect policy findings'],
              ['get_clearance_status', 'Check current clearance'],
            ].map(([tool, desc]) => (
              <li key={tool}>
                <code>{tool}</code>
                <small>{desc}</small>
              </li>
            ))}
          </ul>
        </Panel>
        <Panel title="Try in Claude" icon={<FileText size={18} />}>
          <div className="section-pad">
            <blockquote className="prompt-quote">{demoPrompt}</blockquote>
            <button className="secondary" data-sound="copy" onClick={() => void copy(demoPrompt)}>
              <Copy size={15} />
              Copy prompt
            </button>
          </div>
        </Panel>
      </div>
      <div className="notice">
        <Landmark size={18} />
        <span>
          TrustGate performs zero AI inference and stores no LLM API keys. Deterministic policies
          evaluate every proposal on the server. The connector can submit proposals; only authorized
          human reviewers can issue an approval.
        </span>
      </div>
      {error && <ErrorBox message={error} />}
    </>
  )
}

export function TeamPage({ user, reviewer, notify }: PageProps & { user: User }) {
  const users = useData<WorkspaceUser[]>('/users', reviewer),
    action = useAction(),
    [passwordOpen, setPasswordOpen] = useState(false),
    [addOpen, setAddOpen] = useState(false)

  function updateMember(member: WorkspaceUser, patch: { role?: string; is_active?: boolean }) {
    void action.run(async () => {
      await api('/users/' + member.id, 'PATCH', patch)
      refresh()
      playFeedback('confirm')
      notify('Member access updated')
    })
  }

  return (
    <>
      <PageTitle
        section="Workspace security"
        title="Team & access"
        description="Manage your password and authorized members inside this workspace."
        action={
          <div className="actions">
            <button className="secondary" onClick={() => setPasswordOpen(true)}>
              <KeyRound size={15} />
              Change password
            </button>
            {reviewer && (
              <button className="primary" onClick={() => setAddOpen(true)}>
                <UserPlus size={16} />
                Add user
              </button>
            )}
          </div>
        }
      />
      <div className="facts">
        <div>
          <small>Signed-in account</small>
          <strong>{user.email}</strong>
        </div>
        <div>
          <small>Role</small>
          <Badge value={user.role} />
        </div>
        <div>
          <small>Workspace</small>
          <strong>{user.workspace}</strong>
        </div>
      </div>
      {action.error && <ErrorBox message={action.error} />}
      {reviewer ? (
        <Panel title="Workspace members" icon={<Users size={18} />}>
          {users.error ? (
            <ErrorBox message={users.error.message} retry={() => void users.refetch()} />
          ) : !users.data ? (
            <Loading />
          ) : !users.data.length ? (
            <Empty>No members found.</Empty>
          ) : (
            <div className="table-scroll">
              <table>
                <thead>
                  <tr>
                    <th>Member</th>
                    <th>Role</th>
                    <th>Status</th>
                    <th>Access</th>
                  </tr>
                </thead>
                <tbody>
                  {users.data.map((m) => {
                    const self = m.id === user.id
                    return (
                      <tr key={m.id}>
                        <td>
                          <span className="identity">
                            <Avatar name={m.email} />
                            <span>
                              <strong>{m.email}</strong>
                              <small>{self ? 'Current session' : 'Workspace member'}</small>
                            </span>
                          </span>
                        </td>
                        <td>
                          {self ? (
                            <Badge value={m.role} />
                          ) : (
                            <select
                              className="inline-select"
                              aria-label={'Role for ' + m.email}
                              value={m.role}
                              disabled={action.busy}
                              onChange={(e) => updateMember(m, { role: e.target.value })}
                            >
                              <option value="REVIEWER">Reviewer</option>
                              <option value="VIEWER">Viewer</option>
                            </select>
                          )}
                        </td>
                        <td>
                          <Badge value={m.is_active ? 'ACTIVE' : 'INACTIVE'} />
                        </td>
                        <td>
                          {self ? (
                            <small>Protected</small>
                          ) : (
                            <button
                              className="small-button"
                              disabled={action.busy}
                              onClick={() => updateMember(m, { is_active: !m.is_active })}
                            >
                              {m.is_active ? 'Deactivate' : 'Reactivate'}
                            </button>
                          )}
                        </td>
                      </tr>
                    )
                  })}
                </tbody>
              </table>
            </div>
          )}
        </Panel>
      ) : (
        <Panel title="Access policy" icon={<ShieldCheck size={18} />}>
          <div className="section-pad">
            <p>
              Viewer accounts have read-only access to workspace records. Ask an authorized Reviewer
              to add or modify team member access.
            </p>
          </div>
        </Panel>
      )}
      <div className="notice">
        <Landmark size={18} />
        <span>
          Public self-registration on the sign-in screen is disabled by design to protect vendor
          authorization boundaries. Reviewers provision workspace accounts here; MCP connectors
          cannot manage users or passwords.
        </span>
      </div>
      {passwordOpen && (
        <ChangePasswordForm notify={notify} onClose={() => setPasswordOpen(false)} />
      )}
      {addOpen && <AddUserForm notify={notify} onClose={() => setAddOpen(false)} />}
    </>
  )
}
