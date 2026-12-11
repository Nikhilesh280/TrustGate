import { useState, type FormEvent } from 'react'
import { Link, useParams } from 'react-router-dom'
import {
  Activity,
  ArrowLeft,
  Check,
  FileDiff,
  FolderCheck,
  Pencil,
  Scale,
  ShieldCheck,
  X,
} from 'lucide-react'
import { api, refresh, useData } from './api'
import { playFeedback } from './feedback'
import {
  Badge,
  date,
  display,
  Empty,
  ErrorBox,
  Loading,
  Modal,
  money,
  PageTitle,
  Panel,
  pretty,
  scopeNames,
  SourceBadge,
  Timeline,
  useAction,
} from './ui'
import { ChangeForm, type PageProps } from './forms'
import type { Audit, Change, Evidence, Finding } from './types'

function changeType(row: Finding): string {
  if (!row.changed && !row.policy_code) return 'Unchanged'
  if (row.proposed == null && row.policy_code === 'TG-010') return 'Unknown'
  switch (row.policy_code) {
    case 'TG-001':
      return 'Sensitive data added'
    case 'TG-002':
      return 'Permission escalated'
    case 'TG-003':
      return 'Prohibited integration'
    case 'TG-004':
      return 'AI policy violation'
    case 'TG-005':
      return 'Retention exceeded'
    case 'TG-006':
      return 'Spend increased'
    case 'TG-007':
      return 'Evidence missing'
    case 'TG-008':
      return 'Evidence invalid'
    case 'TG-009':
      return 'Passport expired'
    case 'TG-011':
      return 'Passport superseded'
    default:
      return row.changed ? 'Permitted change' : 'Policy check'
  }
}

function Decision({
  request,
  mode,
  onClose,
  notify,
}: {
  request: Change
  mode: 'approve' | 'reject'
  onClose: () => void
  notify: PageProps['notify']
}) {
  const action = useAction(),
    approve = mode === 'approve'
  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const data = new FormData(event.currentTarget)
    void action.run(async () => {
      await api('/requests/' + request.id + '/' + mode, 'POST', {
        revision: request.revision,
        reason: data.get('reason'),
        confirm_reviews: data.get('review') === 'on',
      })
      refresh()
      playFeedback(approve ? 'confirm' : 'danger')
      notify(approve ? 'Approval recorded' : 'Request rejected')
      onClose()
    })
  }
  return (
    <Modal title={approve ? 'Approve change request' : 'Reject change request'} onClose={onClose}>
      <p>
        Record a decision on <strong>{request.request_code}</strong>, revision {request.revision}.
      </p>
      <form className="form" onSubmit={submit}>
        <label>
          Decision reason
          <textarea
            name="reason"
            minLength={3}
            maxLength={1000}
            required
            placeholder="Explain your decision"
          />
        </label>
        {approve && request.evaluation.review_count > 0 && (
          <label className="check-label">
            <input required type="checkbox" name="review" />I have completed the required reviews
            and authorize the proposed scope.
          </label>
        )}
        {action.error && <ErrorBox message={action.error} />}
        <button disabled={action.busy} className={approve ? 'primary' : 'danger'}>
          {approve ? 'Confirm approval' : 'Confirm rejection'}
        </button>
      </form>
    </Modal>
  )
}

export function RequestPage({ reviewer, notify }: PageProps) {
  const { id } = useParams(),
    q = useData<Change>('/requests/' + id),
    audit = useData<Audit[]>('/audit?entity_id=' + id)
  const evidence = useData<Evidence[]>('/vendors/' + q.data?.vendor_id + '/evidence', !!q.data)
  const [userFilter, setUserFilter] = useState(''),
    [edit, setEdit] = useState<Change>(),
    [decision, setDecision] = useState<{ mode: 'approve' | 'reject'; record: Change }>()
  if (q.error) return <ErrorBox message={q.error.message} retry={() => void q.refetch()} />
  if (!q.data) return <Loading />
  const r = q.data,
    ev = r.evaluation,
    pending = r.workflow_status === 'PENDING_REVIEW'
  const defaultFilter =
    ev.changes > 0
      ? 'changed'
      : ev.blocking_count > 0
        ? 'BLOCKING'
        : ev.review_count > 0
          ? 'REVIEW'
          : 'unchanged'
  const filter = userFilter || defaultFilter
  const rows =
    filter === 'changed'
      ? ev.diff.filter((d) => d.changed)
      : filter === 'unchanged'
        ? ev.diff.filter((d) => !d.changed)
        : ev.findings.filter((d) => d.severity === filter)
  const eligible = pending && ev.clearance !== 'HOLD' && ev.blocking_count === 0
  return (
    <>
      <Link to="/requests" className="back-link">
        <ArrowLeft size={14} />
        Review queue
      </Link>
      <PageTitle
        section={r.request_code + ' · Revision ' + r.revision}
        title={r.title}
        description={r.description}
        action={
          reviewer &&
          pending && (
            <button className="secondary" onClick={() => setEdit(r)}>
              <Pencil size={15} />
              Edit proposed scope
            </button>
          )
        }
      />
      <div className="review-state">
        <span className="identity">
          <span className="icon-tile mint">
            <ShieldCheck size={19} />
          </span>
          <span>
            <strong>
              <Link to={'/vendors/' + r.vendor_id}>{r.vendor_name}</Link>
            </strong>
            <small>Base passport v{r.base_version}</small>
          </span>
        </span>
        <span>
          <small>Request source</small>
          <SourceBadge source={r.source} />
        </span>
        <span>
          <small>Review status</small>
          <b>{pretty(r.workflow_status)}</b>
        </span>
        <Badge value={ev.clearance} />
      </div>
      <div className="facts facts-six">
        <div>
          <small>Detected changes</small>
          <strong>{ev.changes}</strong>
        </div>
        <div>
          <small>Blocking violations</small>
          <strong className={ev.blocking_count > 0 ? 'tone-bad' : ''}>{ev.blocking_count}</strong>
        </div>
        <div>
          <small>Review required</small>
          <strong className={ev.review_count > 0 ? 'tone-amber' : ''}>{ev.review_count}</strong>
        </div>
        <div>
          <small>Approved contract</small>
          <strong>{money(r.approved_scope.annual_spend_minor)}</strong>
        </div>
        <div>
          <small>Proposed contract</small>
          <strong>{money(r.proposed_scope.annual_spend_minor)}</strong>
        </div>
        <div>
          <small>Annual spend change</small>
          <strong>{money(ev.additional_spend_minor)}</strong>
        </div>
      </div>
      <Panel title="Vendor Risk Diff" icon={<FileDiff size={19} />}>
        <div className="tabs" role="group" aria-label="Filter scope differences">
          {[
            ['changed', 'All changes', ev.changes],
            ['BLOCKING', 'Blocking', ev.blocking_count],
            ['REVIEW', 'Review required', ev.review_count],
            ['unchanged', 'Unchanged', ev.diff.filter((d) => !d.changed).length],
          ].map(([v, l, n]) => (
            <button
              key={v}
              aria-pressed={filter === v}
              className={filter === v ? 'selected' : ''}
              onClick={() => setUserFilter(String(v))}
            >
              {l}
              <span>{n}</span>
            </button>
          ))}
        </div>
        {rows.length ? (
          <div className="table-scroll">
            <table className="diff">
              <thead>
                <tr>
                  <th>Security parameter</th>
                  <th>Approved scope</th>
                  <th>Proposed scope</th>
                  <th>Policy assessment</th>
                </tr>
              </thead>
              <tbody>
                {rows.map((d, i) => (
                  <tr
                    key={d.field + '-' + (d.policy_code || i)}
                    className={'diff-row diff-row-' + d.severity}
                  >
                    <td>
                      <strong>{scopeNames[d.field] || pretty(String(d.field))}</strong>
                      <small>{changeType(d)}</small>
                    </td>
                    <td>{display(String(d.field), d.approved)}</td>
                    <td>{display(String(d.field), d.proposed)}</td>
                    <td>
                      <div className="assessment-badges">
                        <Badge value={d.severity} />
                        {d.policy_code && <code>{d.policy_code}</code>}
                      </div>
                      <small>{d.explanation}</small>
                      {d.resolution && <small className="resolution-note">{d.resolution}</small>}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <Empty>No scope fields in this view.</Empty>
        )}
      </Panel>
      <div className="overview-grid">
        <Panel title="Policy findings" icon={<Scale size={18} />}>
          <ul className="findings">
            {ev.findings.map((f, i) => (
              <li key={(f.policy_code || '') + i}>
                <div>
                  <code>{f.policy_code}</code>
                  <Badge value={f.severity} />
                </div>
                <strong>{f.explanation}</strong>
                {f.resolution && <p>{f.resolution}</p>}
              </li>
            ))}
            {!ev.findings.length && <li>No open policy findings.</li>}
          </ul>
        </Panel>
        <Panel
          title="Supporting evidence"
          icon={<FolderCheck size={18} />}
          link={{ to: '/evidence', text: 'Open evidence' }}
        >
          {evidence.error ? (
            <ErrorBox message={evidence.error.message} retry={() => void evidence.refetch()} />
          ) : !evidence.data ? (
            <Loading />
          ) : evidence.data.length ? (
            <ul className="findings">
              {evidence.data.map((e) => (
                <li key={e.id}>
                  <div>
                    <strong>{e.title}</strong>
                    <Badge value={e.status} />
                  </div>
                  <small>
                    {e.mandatory ? 'Mandatory control · ' : ''}Review deadline {date(e.expires_at)}
                  </small>
                </li>
              ))}
            </ul>
          ) : (
            <Empty>No evidence recorded.</Empty>
          )}
        </Panel>
      </div>
      {reviewer && pending && (
        <section className="decision-bar">
          <div>
            <h2>Human decision</h2>
            <p>
              {eligible
                ? 'Review the findings and record your decision.'
                : 'Resolve blocking conditions before approval.'}
            </p>
          </div>
          <div className="actions">
            <button
              className="secondary"
              onClick={() => setDecision({ mode: 'reject', record: r })}
            >
              <X size={15} />
              Reject
            </button>
            <button
              disabled={!eligible}
              className="primary"
              onClick={() => setDecision({ mode: 'approve', record: r })}
            >
              <Check size={16} />
              Approve
            </button>
          </div>
        </section>
      )}
      {r.decision && (
        <Panel title="Recorded decision" icon={<ShieldCheck size={18} />}>
          <div className="section-pad">
            <p>
              <strong>{pretty(r.decision.decision)}</strong> · Revision{' '}
              {r.decision.request_revision} · {date(r.decision.created_at)}
            </p>
            <p>{r.decision.reason}</p>
            <Link className="text-link" to={'/vendors/' + r.vendor_id}>
              View vendor passport history
            </Link>
          </div>
        </Panel>
      )}
      <Panel title="Request activity" icon={<Activity size={18} />}>
        {audit.error ? (
          <ErrorBox message={audit.error.message} retry={() => void audit.refetch()} />
        ) : audit.data ? (
          <Timeline rows={audit.data.filter((a) => a.entity_id === id)} />
        ) : (
          <Loading />
        )}
      </Panel>
      {edit && <ChangeForm change={edit} onClose={() => setEdit(undefined)} notify={notify} />}{' '}
      {decision && (
        <Decision
          mode={decision.mode}
          request={decision.record}
          onClose={() => setDecision(undefined)}
          notify={notify}
        />
      )}
    </>
  )
}
