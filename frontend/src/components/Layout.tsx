import { Suspense, useEffect } from 'react'
import { NavLink, Outlet, useLocation } from 'react-router-dom'
import ErrorBoundary from './ErrorBoundary'
import { links, pageTitle } from './nav'

export default function Layout() {
  const { pathname } = useLocation()
  useEffect(() => {
    document.title = `${pageTitle(pathname)} · NEXUS`
  }, [pathname])

  return (
    <div className="min-h-screen flex flex-col md:flex-row">
      <a href="#main" className="sr-only focus:not-sr-only focus:absolute focus:left-2 focus:top-2 focus:z-50 focus:rounded-md focus:bg-accent focus:px-3 focus:py-2 focus:text-navy">
        Skip to main content
      </a>
      <aside className="bg-surface border-b md:border-b-0 md:border-r border-white/10 md:w-60 shrink-0">
        <div className="p-4">
          <div className="text-xl font-bold text-accent tracking-wide">NEXUS</div>
          <div className="text-xs text-slate-400">Change One Thing. Discover Everything That Follows.</div>
        </div>
        <nav aria-label="Main" className="flex md:flex-col gap-1 px-2 pb-3 overflow-x-auto">
          {links.map(([to, label]) => (
            <NavLink key={to} to={to} end={to === '/'}
              className={({ isActive }) =>
                `whitespace-nowrap rounded-md px-3 py-2 text-sm transition-colors ${
                  isActive ? 'bg-accent/15 text-accent' : 'text-slate-300 hover:bg-white/5'}`}>
              {label}
            </NavLink>
          ))}
        </nav>
      </aside>
      <main id="main" tabIndex={-1} className="min-w-0 flex-1 p-4 md:p-8 focus:outline-none">
        <ErrorBoundary key={pathname}>
          <Suspense fallback={<div role="status" className="text-slate-400">Loading…</div>}>
            <Outlet />
          </Suspense>
        </ErrorBoundary>
      </main>
    </div>
  )
}
