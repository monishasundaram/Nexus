import { Suspense, useEffect, useState } from 'react'
import { NavLink, Outlet, useLocation } from 'react-router-dom'
import { api, type Health } from '../api/client'
import ErrorBoundary from './ErrorBoundary'
import { links, pageTitle } from './nav'
import { statusView } from './systemStatus'

const LED = { ok: 'bg-ok', warn: 'bg-warn', down: 'bg-danger', checking: 'bg-slate-500' } as const

/** Live backend status in the top bar. It polls the real /health endpoint every 30 seconds. */
function SystemStatus() {
  const [health, setHealth] = useState<Health | 'error' | null>(null)
  useEffect(() => {
    let cancelled = false
    const check = () =>
      api<Health>('/health')
        .then((h) => { if (!cancelled) setHealth(h) })
        .catch(() => { if (!cancelled) setHealth('error') })
    void check()
    const timer = window.setInterval(check, 30_000)
    return () => { cancelled = true; window.clearInterval(timer) }
  }, [])
  const view = statusView(health)
  return (
    <div role="status" className="flex items-center gap-2 text-slate-300">
      <span aria-hidden="true" className={`inline-block h-2.5 w-2.5 ${LED[view.tone]}`} />
      <span>{view.text}</span>
    </div>
  )
}

export default function Layout() {
  const { pathname } = useLocation()
  useEffect(() => {
    document.title = `${pageTitle(pathname)} · NEXUS`
  }, [pathname])

  return (
    <div className="min-h-screen flex flex-col md:flex-row">
      <a href="#main" className="sr-only focus:not-sr-only focus:absolute focus:left-2 focus:top-2 focus:z-50 focus:bg-accent focus:px-3 focus:py-2 focus:text-navy">
        Skip to main content
      </a>
      <aside className="bg-surface border-b md:border-b-0 md:border-r border-steel md:w-60 shrink-0">
        <div className="hazard-stripe" aria-hidden="true" />
        <div className="p-4">
          <div className="font-mono text-2xl font-bold tracking-[0.35em] text-accent">NEXUS</div>
          <div className="mt-1 text-[11px] uppercase tracking-widest text-slate-400">What-if workstation</div>
          <div className="mt-2 text-xs text-slate-400">Change One Thing. Discover Everything That Follows.</div>
        </div>
        <nav aria-label="Main" className="flex md:flex-col gap-1 px-2 pb-3 overflow-x-auto">
          {links.map(([to, label], i) => (
            <NavLink key={to} to={to} end={to === '/'}
              className={({ isActive }) =>
                `whitespace-nowrap border-l-2 px-3 py-2 text-xs font-semibold uppercase tracking-wider transition-colors ${
                  isActive ? 'border-accent bg-accent/10 text-accent' : 'border-transparent text-slate-300 hover:border-white/30 hover:bg-white/5'}`}>
              <span aria-hidden="true" className="mr-2 font-mono text-slate-400">{String(i + 1).padStart(2, '0')}</span>
              {label}
            </NavLink>
          ))}
        </nav>
      </aside>
      <div className="flex min-w-0 flex-1 flex-col">
        <header className="flex flex-wrap items-center justify-between gap-x-6 gap-y-1 border-b border-steel bg-surface px-4 py-2 font-mono text-[11px] uppercase tracking-widest md:px-8">
          <div className="text-slate-300"><span className="text-accent">NEXUS</span> // {pageTitle(pathname)}</div>
          <SystemStatus />
        </header>
        <main id="main" tabIndex={-1} className="min-w-0 flex-1 p-4 md:p-8 focus:outline-none">
          <ErrorBoundary key={pathname}>
            <Suspense fallback={<div role="status" className="text-slate-400">Loading…</div>}>
              <Outlet />
            </Suspense>
          </ErrorBoundary>
        </main>
      </div>
    </div>
  )
}
