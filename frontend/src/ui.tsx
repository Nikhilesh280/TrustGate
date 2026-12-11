import { useEffect, useId, useRef, useState, type ReactNode } from 'react'
import { useIsFetching, useQueryClient } from '@tanstack/react-query'
import {
  AlertCircle,
  ArrowRight,
  Cable,
  Check,
  CheckCircle2,
  Circle,
  Clock3,
  FileSearch,
  Info,
  RefreshCw,
  ShieldAlert,
  User,
  X,
} from 'lucide-react'
import { Link } from 'react-router-dom'
import type { Audit } from './types'

const ACRONYMS: Record<string, string> = {
  mcp: 'MCP',
  ai: 'AI',
  crm: 'CRM',
  inr: 'INR',
  iso: 'ISO',
  soc: 'SOC',
  id: 'ID',
}

export const pretty = (value: string | undefined | null) => {
  if (!value) return 'Unknown'
  const words = value.replaceAll('_', ' ').toLowerCase().split(/\s+/)
  return words
    .map((word, index) =>
      ACRONYMS[word]
        ? ACRONYMS[word]
        : index === 0
          ? word.replace(/^./, (c) => c.toUpperCase())
          : word,
    )
    .join(' ')
}

export const plural = (count: number, singular: string, pluralForm = singular + 's') =>
  `${count} ${count === 1 ? singular : pluralForm}`

export const money = (value: number | undefined | null) =>
  value == null
    ? 'Unknown'
    : new Intl.NumberFormat('en-IN', {
        style: 'currency',
        currency: 'INR',
        maximumFractionDigits: Number.isInteger(value / 100) ? 0 : 2,
      }).format(value / 100)

export const date = (value?: string) =>
  value
    ? new Date(value).toLocaleDateString('en-GB', {
        day: 'numeric',
        month: 'short',
        year: 'numeric',
      })
    : '—'

export const time = (value: string) =>
  new Date(value).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })

export const err = (error: unknown) =>
  error instanceof Error ? error.message : 'Please try again.'

export const scopeNames: Record<string, string> = {
  data_categories: 'Data access',
  permission: 'System permission',
  integrations: 'Integrations',
  ai_training: 'AI training',
  retention_days: 'Retention period',
  annual_spend_minor: 'Annual authorization',
  business_purpose: 'Business purpose',
  DATA_PROCESSING_AGREEMENT: 'Data processing agreement',
  ACCESS_CONTROL: 'Access control statement',
  passport_expiry: 'Trust Passport expiry',
  base_version: 'Base passport version',
}

export function display(field: string, value: unknown): string {
  if (value == null) return 'Unknown'
  if (field === 'annual_spend_minor') return money(Number(value))
  if (field === 'retention_days') return value + ' days'
  if (Array.isArray(value))
    return value.length ? value.map((x) => pretty(String(x))).join(', ') : 'None'
  if (typeof value === 'boolean') return value ? 'Permitted' : 'Prohibited'
  return field === 'business_purpose' ? String(value) : pretty(String(value))
}

export function downloadCsv(filename: string, headers: string[], rows: unknown[][]) {
  const escapeCell = (raw: unknown) => {
    const text = String(raw ?? '')
    const guarded = /^[=+\-@\t\r]/.test(text) ? "'" + text : text
    return '"' + guarded.replaceAll('"', '""') + '"'
  }
  const csv = [
    headers.map(escapeCell).join(','),
    ...rows.map((r) => r.map(escapeCell).join(',')),
  ].join('\r\n')
  const blob = new Blob([csv], { type: 'text/csv;charset=utf-8;' })
  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url
  link.download = filename
  document.body.appendChild(link)
  link.click()
  link.remove()
  URL.revokeObjectURL(url)
}

export function Brand() {
  return (
    <span className="brand">
      <img src="/gate.svg" alt="" />
      TrustGate
    </span>
  )
}

export function Badge({ value }: { value: string }) {
  const key = (value || '').toUpperCase()
  const good =
    /CLEARED|APPROVED|ACCEPTED|ELIGIBLE|PERMITTED|RESOLVED|ACTIVE/.test(key) &&
    !/INACTIVE/.test(key)
  const bad = /HOLD|BLOCK|EXPIRED|REJECTED|MISSING|CRITICAL|PROHIBITED|INACTIVE/.test(key)
  const amber = /REVIEW|PENDING|WARNING/.test(key)
  const info = /INFO|MODIFIED/.test(key)
  const Icon = good ? CheckCircle2 : bad ? ShieldAlert : amber ? Clock3 : info ? Info : Circle
  const tone = good ? 'good' : bad ? 'bad' : amber ? 'amber' : info ? 'info' : 'neutral'
  return (
    <span className={'badge ' + tone}>
      <Icon size={13} />
      {pretty(value)}
    </span>
  )
}

export function SourceBadge({ source }: { source: string }) {
  const mcp = source === 'CLAUDE_MCP'
  return (
    <span className={'source-pill ' + (mcp ? 'source-mcp' : 'source-human')}>
      {mcp ? <Cable size={12} /> : <User size={12} />}
      {mcp ? 'Claude MCP' : 'Human'}
    </span>
  )
}

export function LiveSync() {
  const client = useQueryClient()
  const fetching = useIsFetching({ predicate: (q) => q.queryKey[0] !== 'session' }) > 0
  const [syncedAt, setSyncedAt] = useState(() =>
    new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' }),
  )
  useEffect(() => {
    return client.getQueryCache().subscribe((event) => {
      if (event.type === 'updated' && event.action.type === 'success') {
        setSyncedAt(
          new Date().toLocaleTimeString([], {
            hour: '2-digit',
            minute: '2-digit',
            second: '2-digit',
          }),
        )
      }
    })
  }, [client])
  return (
    <span
      className={'sync-pill' + (fetching ? ' syncing' : '')}
      title="Automatic workspace polling"
    >
      {fetching ? <RefreshCw size={12} className="spin" /> : <span className="sync-dot" />}
      <span className="sync-label">{fetching ? 'Syncing…' : `Synced ${syncedAt}`}</span>
    </span>
  )
}

export function Avatar({ name }: { name: string }) {
  const palettes = ['mint', 'peach', 'blue', 'lavender', 'lemon']
  const initials = name?.match(/[A-Z]/g)?.slice(0, 2).join('') || name?.slice(0, 2).toUpperCase()
  return (
    <span className={'avatar ' + palettes[(name?.charCodeAt(0) || 0) % 5]} aria-hidden="true">
      {initials}
    </span>
  )
}

export function PageTitle({
  section,
  title,
  description,
  action,
}: {
  section?: string
  title: string
  description?: string
  action?: ReactNode
}) {
  return (
    <header className="page-heading">
      <div>
        {section && (
          <div className="overline">
            <span className="short-rule" />
            {section}
          </div>
        )}
        <h1>{title}</h1>
        {description && <p>{description}</p>}
      </div>
      {action}
    </header>
  )
}

export function Panel({
  title,
  icon,
  link,
  children,
}: {
  title: string
  icon?: ReactNode
  link?: { to: string; text: string }
  children: ReactNode
}) {
  return (
    <section className="panel">
      <div className="panel-head">
        <h2>
          {icon}
          {title}
        </h2>
        {link && (
          <Link className="text-link" to={link.to}>
            {link.text}
            <ArrowRight size={14} />
          </Link>
        )}
      </div>
      {children}
    </section>
  )
}

export function Empty({ children }: { children: ReactNode }) {
  return (
    <div className="empty">
      <FileSearch size={24} />
      {children}
    </div>
  )
}

export function Loading() {
  return (
    <div className="skeletons" role="status" aria-label="Loading">
      <i />
      <i />
      <i />
    </div>
  )
}

export function ErrorBox({ message, retry }: { message: string; retry?: () => void }) {
  return (
    <div className="error" role="alert">
      <AlertCircle size={17} />
      <span>{message}</span>
      {retry && <button onClick={retry}>Retry</button>}
    </div>
  )
}

export function Modal({
  title,
  onClose,
  children,
}: {
  title: string
  onClose: () => void
  children: ReactNode
}) {
  const dialog = useRef<HTMLDialogElement>(null)
  const id = useId()
  useEffect(() => {
    const el = dialog.current
    el?.showModal()
    return () => el?.close()
  }, [])
  return (
    <dialog
      ref={dialog}
      aria-labelledby={id}
      onCancel={(e) => {
        e.preventDefault()
        onClose()
      }}
    >
      <div className="panel-head">
        <h2 id={id}>{title}</h2>
        <button className="icon-button" aria-label="Close dialog" onClick={onClose}>
          <X size={18} />
        </button>
      </div>
      <div className="dialog-body">{children}</div>
    </dialog>
  )
}

export function useAction() {
  const [busy, setBusy] = useState(false),
    [error, setError] = useState('')
  async function run(fn: () => Promise<void>) {
    if (busy) return
    setError('')
    setBusy(true)
    try {
      await fn()
    } catch (e) {
      setError(err(e))
    } finally {
      setBusy(false)
    }
  }
  return { busy, error, run }
}

export function Timeline({ rows }: { rows: Audit[] }) {
  if (!rows.length) return <Empty>No activity recorded.</Empty>
  return (
    <ol className="timeline">
      {rows.map((a) => (
        <li key={a.id}>
          <span className="event-icon">
            <Check size={13} />
          </span>
          <div>
            <strong>{pretty(a.action)}</strong>
            {typeof a.detail === 'string' && a.detail && <p>{a.detail}</p>}
            <small>
              {a.actor} · {date(a.created_at)} at {time(a.created_at)}
            </small>
          </div>
        </li>
      ))}
    </ol>
  )
}
