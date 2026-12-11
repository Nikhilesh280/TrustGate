import { useEffect, useState, type FormEvent } from 'react'
import { createRoot } from 'react-dom/client'
import {
  BrowserRouter,
  Link,
  NavLink,
  Navigate,
  Route,
  Routes,
  useLocation,
} from 'react-router-dom'
import { QueryClientProvider, useQuery } from '@tanstack/react-query'
import {
  Activity,
  ArrowRight,
  Building2,
  Cable,
  Check,
  ChevronRight,
  CircleHelp,
  ClipboardList,
  Fingerprint,
  FolderCheck,
  LayoutDashboard,
  LockKeyhole,
  LogOut,
  Menu,
  PanelLeftClose,
  PanelLeftOpen,
  ShieldCheck,
  Users,
  Waypoints,
  X,
  Eye,
  EyeOff,
} from 'lucide-react'
import '@fontsource-variable/dm-sans/wght.css'
import '@fontsource/instrument-serif/latin-400.css'
import '@fontsource/instrument-serif/latin-400-italic.css'
import './style.css'
import { api, ApiError, cache, clearSession } from './api'
import { Brand, Empty, ErrorBox, LiveSync, Loading, useAction } from './ui'
import { SoundToggle, useClickFeedback } from './feedback'
import {
  AuditPage,
  ConnectPage,
  Dashboard,
  EvidencePage,
  Queue,
  Registry,
  TeamPage,
  VendorPage,
} from './workspace'
import { RequestPage } from './review'
import type { User } from './types'

export function GateArt() {
  return (
    <div className="gate-art" aria-hidden="true">
      <div className="art-grid" />
      <div className="gate-shadow" />
      <div className="gate-sculpture">
        {[0, 1, 2, 3].map((i) => (
          <div className={'gate-layer gate-layer-' + i} key={i}>
            <i />
          </div>
        ))}
      </div>
      <span className="cross cross-one">+</span>
      <span className="cross cross-two">+</span>
    </div>
  )
}
function Login({ onLogin }: { onLogin: () => void }) {
  const action = useAction(),
    [visible, setVisible] = useState(false)
  const submit = (e: FormEvent<HTMLFormElement>) => {
    e.preventDefault()
    const fields = new FormData(e.currentTarget)
    void action.run(async () => {
      await api('/auth/login', 'POST', {
        email: fields.get('email'),
        password: fields.get('password'),
      })
      onLogin()
    })
  }
  return (
    <main className="login-shell">
      <section className="login-main">
        <div className="login-top">
          <Brand />
          <SoundToggle />
        </div>
        <div className="login-fields">
          <div className="overline">
            <span className="short-rule" />
            Workspace access
          </div>
          <h1>
            Welcome <em>back.</em>
          </h1>
          <p>Sign in to your vendor clearance workspace.</p>
          <form onSubmit={submit} className="form">
            <label>
              Email address
              <input
                type="email"
                name="email"
                autoComplete="username"
                placeholder="you@company.com"
                required
                maxLength={254}
              />
            </label>
            <label>
              Password
              <div className="password-input">
                <input
                  type={visible ? 'text' : 'password'}
                  name="password"
                  autoComplete="current-password"
                  placeholder="Enter your password"
                  required
                  maxLength={256}
                />
                <button
                  type="button"
                  className="password-eye"
                  aria-label={visible ? 'Hide password' : 'Show password'}
                  aria-pressed={visible}
                  onClick={() => setVisible(!visible)}
                >
                  {visible ? <EyeOff size={17} /> : <Eye size={17} />}
                </button>
              </div>
            </label>
            {action.error && <ErrorBox message={action.error} />}
            <button className="primary login-submit" disabled={action.busy}>
              {action.busy ? 'Signing in…' : 'Sign in'}
              <ArrowRight size={17} />
            </button>
          </form>
          <div className="login-help">
            <CircleHelp size={16} />
            <span>
              Invite-only workspace. Ask a reviewer in your workspace to add your account, or use
              the evaluator credentials shared privately.
            </span>
          </div>
        </div>
        <div className="login-foot">
          <LockKeyhole size={14} /> Secure workspace sign-in
        </div>
      </section>
      <aside className="login-art-panel">
        <div className="art-heading">
          <span className="art-kicker">
            <ShieldCheck size={16} /> Vendor assurance
          </span>
          <h2>
            Approve the scope.
            <br />
            <em>Verify the evidence.</em>
          </h2>
        </div>
        <GateArt />
        <div className="art-bottom">
          <span>
            <Fingerprint size={17} />
            Trust Passport
          </span>
          <span>Authorization boundary</span>
        </div>
      </aside>
    </main>
  )
}
const links = [
  { path: '/', label: 'Overview', icon: LayoutDashboard },
  { path: '/vendors', label: 'Vendor registry', icon: Building2 },
  { path: '/requests', label: 'Review queue', icon: ClipboardList },
  { path: '/evidence', label: 'Evidence Guard', icon: FolderCheck },
  { path: '/audit', label: 'Audit history', icon: Activity },
  { path: '/connect', label: 'MCP Connect', icon: Cable },
  { path: '/team', label: 'Team & access', icon: Users },
]
function Shell({ user, logout }: { user: User; logout: () => void }) {
  const location = useLocation()
  const [open, setOpen] = useState(false),
    [compact, setCompact] = useState(false),
    [notice, setNotice] = useState('')
  const active = links.find((l) =>
    l.path === '/' ? location.pathname === '/' : location.pathname.startsWith(l.path),
  )
  useEffect(() => {
    setOpen(false)
    window.scrollTo(0, 0)
    document.title = (active?.label || 'Workspace') + ' · TrustGate'
  }, [location.pathname, active?.label])
  useEffect(() => {
    if (!notice) return
    const timer = window.setTimeout(() => setNotice(''), 4200)
    return () => clearTimeout(timer)
  }, [notice])
  useEffect(() => {
    if (!open) return
    const close = (e: KeyboardEvent) => {
      if (e.key === 'Escape') setOpen(false)
    }
    document.addEventListener('keydown', close)
    return () => document.removeEventListener('keydown', close)
  }, [open])
  const reviewer = user.role === 'REVIEWER'
  return (
    <div className={'app-shell' + (compact ? ' compact' : '') + (open ? ' nav-open' : '')}>
      <a href="#content" className="skip">
        Skip to content
      </a>
      {open && (
        <button className="scrim" aria-label="Close navigation" onClick={() => setOpen(false)} />
      )}
      <aside className="sidebar">
        <Link to="/" className="brand-home" aria-label="TrustGate overview">
          <Brand />
        </Link>
        <button
          className="mobile-close icon-button"
          aria-label="Close navigation"
          onClick={() => setOpen(false)}
        >
          <X size={18} />
        </button>
        <div className="workspace-id">
          <span className="workspace-symbol">
            <Waypoints size={19} />
          </span>
          <div>
            <strong>{user.workspace || 'TrustGate'}</strong>
            <small>
              {(user.workspace || '').toLowerCase().includes('demo')
                ? 'Demo · Fictional data'
                : 'Workspace'}
            </small>
          </div>
        </div>
        <nav aria-label="Main navigation">
          {links.map(({ path, label, icon: Icon }, i) => (
            <div key={path} className={i === 4 ? 'nav-break' : ''}>
              <NavLink end={path === '/'} to={path} title={label}>
                <Icon size={18} />
                <span>{label}</span>
              </NavLink>
            </div>
          ))}
        </nav>
        <div className="side-bottom">
          <div className="signed-user">
            <span className="user-icon">{user.email.slice(0, 1).toUpperCase()}</span>
            <div>
              <strong title={user.email}>{user.email.split('@')[0]}</strong>
              <small>{reviewer ? 'Reviewer' : 'Viewer'}</small>
            </div>
            <button className="icon-button" aria-label="Sign out" title="Sign out" onClick={logout}>
              <LogOut size={16} />
            </button>
          </div>
        </div>
      </aside>
      <div className="app-main">
        <header className="topbar">
          <div>
            <button
              className="icon-button nav-toggle desktop-only"
              title={compact ? 'Expand navigation' : 'Collapse navigation'}
              aria-label={compact ? 'Expand navigation' : 'Collapse navigation'}
              onClick={() => setCompact(!compact)}
            >
              {compact ? <PanelLeftOpen size={18} /> : <PanelLeftClose size={18} />}
            </button>
            <button
              className="icon-button nav-toggle mobile-only"
              aria-label="Open navigation"
              onClick={() => setOpen(true)}
            >
              <Menu size={20} />
            </button>
            <span>Workspace</span>
            <ChevronRight size={14} />
            <strong>{active?.label || 'Page'}</strong>
          </div>
          <div>
            <LiveSync />
            <span className="top-separator" />
            <SoundToggle />
            <span className="top-separator" />
            <span className="role-pill">
              <ShieldCheck size={14} />
              {reviewer ? 'Reviewer' : 'Viewer'}
            </span>
          </div>
        </header>
        <main key={location.pathname} className="content" id="content">
          <Routes>
            <Route path="/" element={<Dashboard />} />
            <Route path="/login" element={<Navigate to="/" replace />} />
            <Route path="/vendors" element={<Registry reviewer={reviewer} notify={setNotice} />} />
            <Route
              path="/vendors/:id"
              element={<VendorPage reviewer={reviewer} notify={setNotice} />}
            />
            <Route path="/requests" element={<Queue reviewer={reviewer} notify={setNotice} />} />
            <Route
              path="/requests/:id"
              element={<RequestPage reviewer={reviewer} notify={setNotice} />}
            />
            <Route
              path="/evidence"
              element={<EvidencePage reviewer={reviewer} notify={setNotice} />}
            />
            <Route path="/audit" element={<AuditPage notify={setNotice} />} />
            <Route path="/connect" element={<ConnectPage notify={setNotice} />} />
            <Route
              path="/team"
              element={<TeamPage user={user} reviewer={reviewer} notify={setNotice} />}
            />
            <Route
              path="*"
              element={
                <Empty>
                  Page unavailable. <Link to="/">Return to overview</Link>
                </Empty>
              }
            />
          </Routes>
        </main>
      </div>
      {notice && (
        <div role="status" className="toast">
          <Check size={16} />
          {notice}
        </div>
      )}
    </div>
  )
}
function App() {
  useClickFeedback()
  const me = useQuery({
    queryKey: ['session'],
    queryFn: async ({ signal }) => {
      try {
        return await api<User>('/auth/me', 'GET', undefined, signal)
      } catch (e) {
        if (e instanceof ApiError && e.status === 401) return null
        throw e
      }
    },
    staleTime: Infinity,
  })
  const [logoutError, setLogoutError] = useState('')
  useEffect(() => {
    const expire = () => clearSession()
    window.addEventListener('session-expired', expire)
    return () => window.removeEventListener('session-expired', expire)
  }, [])
  async function logout() {
    try {
      await api('/auth/logout', 'POST')
      clearSession()
      setLogoutError('')
    } catch (e) {
      if (e instanceof ApiError && e.status === 401) clearSession()
      else setLogoutError(e instanceof Error ? e.message : 'Sign-out failed.')
    }
  }
  if (me.isLoading)
    return (
      <main className="initial">
        <Brand />
        <Loading />
      </main>
    )
  if (me.error)
    return (
      <main className="initial">
        <Brand />
        <ErrorBox
          message="TrustGate could not reach the workspace. Check the service and try again."
          retry={() => void me.refetch()}
        />
      </main>
    )
  if (!me.data) return <Login onLogin={() => void me.refetch()} />
  return (
    <>
      {logoutError && <ErrorBox message={logoutError} />}
      <Shell user={me.data} logout={() => void logout()} />
    </>
  )
}
createRoot(document.getElementById('root')!).render(
  <QueryClientProvider client={cache}>
    <BrowserRouter>
      <App />
    </BrowserRouter>
  </QueryClientProvider>,
)
