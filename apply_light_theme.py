#!/usr/bin/env python3
"""Installs the NEXUS "Warm Paper" light theme.

Run from the repository root (the folder that contains `frontend` and `backend`):

    python apply_light_theme.py

It works whether you currently have the original navy theme or the tactical theme, and it is safe to keep: nothing outside
`frontend/src`, `docs/theme.md` and one PDF heading colour is touched. To undo it, run `git checkout .` (and delete new files
with `git clean -fd frontend docs` if you want to be thorough) before committing.
"""
import pathlib
import re
import sys

ROOT = pathlib.Path.cwd()
SRC = ROOT / "frontend" / "src"
if not (SRC / "index.css").exists():
    sys.exit("Run this from the repository root (the folder that contains 'frontend' and 'backend').")
if "Warm Paper theme (light)" in (SRC / "index.css").read_text(encoding="utf-8"):
    sys.exit("The light theme is already installed. Nothing to do.")

FILES = {
    'index.css': r'''@import "tailwindcss";

/*
  Warm Paper theme (light).
  Warm stone paper, white cards with soft shadows, serif headings, deep teal accent.
  Two tricks keep the rest of the code unchanged:
  * --color-white is redefined as warm ink, so every white-tinted overlay in the code (border-white/10, bg-white/5)
    becomes a soft ink tint on this light background.
  * The slate text scale is inverted (100 = darkest ... 500 = lightest) so text-slate-100..500 stay readable.
  Text colours keep at least 4.5:1 contrast (checked by tools/browser_audit.py).
*/
@theme {
  --color-navy: #F4F1EA;      /* page paper */
  --color-surface: #FBF9F5;   /* sidebar, top bar, section wrappers */
  --color-card: #FFFFFF;      /* panels */
  --color-field: #FFFFFF;     /* inputs and buttons */
  --color-steel: #E1DBCF;     /* panel borders */
  --color-line: #8F887E;      /* input and button outlines (3:1 on white) */
  --color-accent: #0B5E57;
  --color-onaccent: #FFFFFF;  /* text on accent buttons */
  --color-plasma: #4F46E5;
  --color-danger: #A51616;
  --color-warn: #92400E;
  --color-ok: #166534;

  --color-white: #1C1917;     /* warm ink: see the note above */
  --color-slate-100: #1C1917;
  --color-slate-200: #292524;
  --color-slate-300: #44403C;
  --color-slate-400: #57534E;
  --color-slate-500: #6B655E;

  /* tinted-banner text colours that were light on dark panels */
  --color-amber-200: #92400E;
  --color-red-200: #991B1B;
  --color-red-400: #A51616;
  --color-sky-300: #4338CA;
  --color-violet-300: #4338CA;

  --radius-md: 0.5rem;
  --radius-lg: 0.65rem;
  --radius-xl: 0.9rem;
  --radius-2xl: 1.2rem;

  --font-sans: "Segoe UI Variable Text", "Segoe UI", "Helvetica Neue", Arial, system-ui, sans-serif;
  --font-serif: "Iowan Old Style", "Palatino Linotype", "Book Antiqua", Georgia, serif;
  --font-mono: "Cascadia Mono", "Consolas", ui-monospace, monospace;
}

body {
  margin: 0;
  background-color: var(--color-navy);
  background-image: radial-gradient(1100px 520px at 100% -8%, rgba(15, 118, 110, 0.09), transparent 62%);
  background-attachment: fixed;
  color: #1C1917;
  font-family: var(--font-sans);
  font-variant-numeric: tabular-nums;
}

/* Serif headings give it an editorial, report-like feel */
h1, h2, h3 {
  font-family: var(--font-serif);
  font-weight: 700;
  letter-spacing: -0.01em;
}

/* Panels: white, hairline border, soft shadow */
.bg-card {
  border-color: var(--color-steel);
  box-shadow: 0 1px 2px rgba(28, 25, 23, 0.05), 0 8px 20px -12px rgba(28, 25, 23, 0.16);
}

:focus-visible {
  outline: 2px solid var(--color-accent);
  outline-offset: 2px;
}

* {
  scrollbar-width: thin;
  scrollbar-color: #CFC8BA #FBF9F5;
}

/* React Flow controls and minimap, matched to the panels */
.react-flow__controls {
  box-shadow: 0 1px 3px rgba(28, 25, 23, 0.15);
  border: 1px solid var(--color-steel);
}
.react-flow__controls-button {
  background: #FFFFFF;
  border-bottom: 1px solid var(--color-steel);
  fill: #44403C;
  color: #44403C;
}
.react-flow__controls-button:hover {
  background: var(--color-surface);
  fill: var(--color-accent);
}
.react-flow__attribution {
  background: transparent !important;
}
.react-flow__minimap {
  border: 1px solid var(--color-steel);
  border-radius: 0.5rem;
}
''',
    'components/formStyles.ts': r'''export const inputClass =
  'w-full rounded-md border border-line bg-field px-2.5 py-1.5 text-sm text-slate-100 placeholder:text-slate-500 ' +
  'focus:border-accent focus:outline-none focus:ring-2 focus:ring-accent/30'
export const btn =
  'rounded-md border border-line bg-field px-3 py-1.5 text-sm font-medium text-slate-100 shadow-sm ' +
  'hover:border-accent hover:text-accent disabled:opacity-50 disabled:hover:border-line disabled:hover:text-slate-100'
export const btnPrimary =
  'rounded-md bg-accent px-3 py-1.5 text-sm font-semibold text-onaccent shadow-sm hover:brightness-95 disabled:opacity-50'
export const btnDanger =
  'rounded-md border border-danger/50 bg-field px-3 py-1.5 text-sm font-medium text-red-400 hover:bg-danger/10'
''',
    'components/Layout.tsx': r'''import { Suspense, useEffect, useState } from 'react'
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
      <span aria-hidden="true" className={`inline-block h-2.5 w-2.5 rounded-full ${LED[view.tone]}`} />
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
      <a href="#main" className="sr-only focus:not-sr-only focus:absolute focus:left-2 focus:top-2 focus:z-50 focus:rounded-md focus:bg-accent focus:px-3 focus:py-2 focus:text-onaccent">
        Skip to main content
      </a>
      <aside className="bg-surface border-b md:border-b-0 md:border-r border-steel md:w-60 shrink-0">
        <div className="p-5">
          <div className="font-serif text-3xl font-bold tracking-tight text-accent">Nexus</div>
          <div className="mt-1 text-xs font-semibold uppercase tracking-widest text-slate-400">The what-if engine</div>
          <div className="mt-2 text-xs leading-snug text-slate-400">Change One Thing. Discover Everything That Follows.</div>
        </div>
        <nav aria-label="Main" className="flex md:flex-col gap-1 px-3 pb-4 overflow-x-auto">
          {links.map(([to, label]) => (
            <NavLink key={to} to={to} end={to === '/'}
              className={({ isActive }) =>
                `whitespace-nowrap rounded-lg border-l-[3px] px-3 py-2 text-sm transition-colors ${
                  isActive ? 'border-accent bg-accent/10 font-semibold text-accent' : 'border-transparent text-slate-300 hover:bg-white/5'}`}>
              {label}
            </NavLink>
          ))}
        </nav>
      </aside>
      <div className="flex min-w-0 flex-1 flex-col">
        <header className="flex flex-wrap items-center justify-between gap-x-6 gap-y-1 border-b border-steel bg-surface px-4 py-2.5 text-xs md:px-8">
          <div className="text-slate-400"><span className="font-semibold text-accent">Nexus</span> / {pageTitle(pathname)}</div>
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
''',
    'graph/style.ts': r'''import type { Category, State } from '../types'

// Node colours, tuned for a light background. Category hues stay clearly different from each other.
export const CATEGORY_COLORS: Record<Category, string> = {
  building: '#2563EB', road: '#78716C', electricity: '#CA8A04', water: '#0284C7',
  drainage: '#0D9488', transport: '#9333EA', communication: '#DB2777', generic: '#737373',
}

export const STATE_COLORS: Record<State, string> = {
  operational: '#16A34A', degraded: '#D97706', failed: '#DC2626', maintenance: '#6366F1',
}

export const MARK_COLORS = {
  selected: '#1C1917', upstream: '#4F46E5', downstream: '#0F766E', issue: '#D97706',
} as const
''',
    'components/systemStatus.ts': r'''import type { Health } from '../api/client'

export interface StatusView {
  tone: 'ok' | 'warn' | 'down' | 'checking'
  text: string
}

/** What the top bar says about the backend. It only ever reports what the /health call returned. */
export function statusView(health: Health | 'error' | null): StatusView {
  if (health === null) return { tone: 'checking', text: 'Checking backend' }
  if (health === 'error') return { tone: 'down', text: 'Backend offline' }
  const db = health.database === 'connected' ? 'database connected' : 'database problem'
  return { tone: health.status === 'ok' && health.database === 'connected' ? 'ok' : 'warn', text: `Backend online · ${db} · model ${health.model_version}` }
}
''',
    'components/systemStatus.test.ts': r'''import { describe, expect, it } from 'vitest'
import { statusView } from './systemStatus'

describe('statusView', () => {
  it('says it is checking before the first answer', () => {
    expect(statusView(null)).toEqual({ tone: 'checking', text: 'Checking backend' })
  })
  it('reports a failed call as offline, never as online', () => {
    expect(statusView('error')).toEqual({ tone: 'down', text: 'Backend offline' })
  })
  it('reports exactly what the health call returned', () => {
    expect(statusView({ status: 'ok', database: 'connected', model_version: '1.0.0' })).toEqual({
      tone: 'ok', text: 'Backend online · database connected · model 1.0.0' })
    const bad = statusView({ status: 'ok', database: 'error', model_version: '1.0.0' })
    expect(bad.tone).toBe('warn')
    expect(bad.text).toContain('database problem')
  })
})
''',
    'results/recovery.ts': r'''import type { SimMetrics } from '../types'
import { hours } from './format'

export interface RecoveryView {
  value: string
  sub: string
  tone: 'text-ok' | 'text-warn'
}

/** What the "Recovery" card says. Green only when nothing was lost or service really returns; orange when it does not. */
export function recovery(m: SimMetrics): RecoveryView {
  if (m.impact_score === 0) return { value: 'No loss', sub: 'Nothing lost service at the peak step.', tone: 'text-ok' }
  const hoursText = `Impact-hours: ${m.impact_hours} (score × hours, up to the last event change).`
  if (m.recovered_at !== null)
    return { value: `At ${hours(m.recovered_at)}`, sub: `Service returns to baseline. ${hoursText}`, tone: 'text-ok' }
  return { value: 'Not restored', sub: `Still impacted at the last event change (t=${hours(m.final_time)}). ${hoursText}`, tone: 'text-warn' }
}
''',
    'results/recovery.test.ts': r'''import { describe, expect, it } from 'vitest'
import type { SimMetrics } from '../types'
import { recovery } from './recovery'

const base = { impact_score: 0.455, impact_hours: 0, recovered_at: null, final_time: 0 } as unknown as SimMetrics

describe('recovery card', () => {
  it('is orange, not green, when service is not restored', () => {
    const r = recovery(base)
    expect(r.value).toBe('Not restored')
    expect(r.tone).toBe('text-warn')
  })
  it('is green when service returns to baseline', () => {
    const r = recovery({ ...base, recovered_at: 8, final_time: 8, impact_hours: 2.73 })
    expect(r.value).toContain('8')
    expect(r.tone).toBe('text-ok')
    expect(r.sub).toContain('2.73')
  })
  it('is green when nothing was lost', () => {
    expect(recovery({ ...base, impact_score: 0 })).toMatchObject({ value: 'No loss', tone: 'text-ok' })
  })
})
''',
}

THEME_DOC = r'''# Theme: Warm Paper (light)

A light, calm theme: warm stone paper background, white panels with soft shadows, serif headings, deep teal accent.

## Where the look is defined
| What | File |
|---|---|
| Palette, radii, fonts, panel shadow, scrollbars, graph controls | `frontend/src/index.css` |
| Buttons and inputs | `frontend/src/components/formStyles.ts` |
| Sidebar, top bar with live backend status | `frontend/src/components/Layout.tsx` |
| Graph colours (categories, states, selection marks) | `frontend/src/graph/style.ts` |
| Comparison series colours (fills and text-safe versions) | `frontend/src/compare/format.ts` |

## Palette
| Role | Colour |
|---|---|
| Paper / sidebar / panel | `#F4F1EA` / `#FBF9F5` / `#FFFFFF` |
| Ink (text) | `#1C1917`, muted `#57534E` |
| Accent (deep teal) | `#0B5E57` |
| Secondary (indigo) | `#4F46E5` |
| OK / warning / failure | `#166534` / `#92400E` / `#A51616` |

## How the old dark-theme code keeps working
Two theme variables are redefined in `index.css`, so no class names had to change:
* `--color-white` is warm ink, so overlays such as `border-white/10` and `bg-white/5` become soft ink tints on the light background.
* The `slate` text scale is inverted (`slate-100` darkest, `slate-500` lightest), so `text-slate-300` and friends stay readable.

## Rules that keep it usable
* Text colours keep at least 4.5:1 contrast. `tools/browser_audit.py` checks every page against WCAG 2.1 A/AA.
* Colour never carries meaning alone: states also have words. The recovery card is green only when service returns, orange when it does not.
* The status light in the top bar reports only what the real `/api/health` call returned.
* The report PDF uses the same teal for headings on a white page.

## Changing it
Edit the `@theme` block in `index.css`, then the colour tables listed above. Fonts are system fonts (Segoe UI on Windows, Georgia-style serif for headings), so nothing is downloaded.
'''

# One pass over every hard-coded colour, from either earlier theme to the light palette.
HEX = {
    # navy theme
    "#22D3EE": "#0F766E", "#8B5CF6": "#4F46E5", "#C4B5FD": "#4338CA", "#67E8F9": "#0F766E", "#FCD34D": "#B45309",
    "#F59E0B": "#D97706", "#243049": "#E1DBCF", "#111827": "#FFFFFF", "#182235": "#FFFFFF",
    # tactical theme
    "#FFC107": "#0F766E", "#7FA6C9": "#4F46E5", "#BBD0E6": "#4338CA", "#FFE082": "#0F766E", "#FDBA74": "#B45309",
    "#FB923C": "#D97706", "#2F383F": "#E1DBCF", "#14181B": "#FFFFFF", "#1B2024": "#FFFFFF",
    # shared
    "#94A3B8": "#78716C", "#CBD5E1": "#44403C", "#FFFFFF": "#1C1917", "#22C55E": "#16A34A", "#EF4444": "#DC2626",
    "#F87171": "#DC2626", "#F472B6": "#DB2777", "#86EFAC": "#15803D", "#F9A8D4": "#9D174D",
}
STRINGS = {
    "rgba(255,255,255,0.14)": "rgba(28,25,23,0.22)",
    "rgba(11,16,32,0.7)": "rgba(244,241,234,0.7)",
    "rgba(13,15,16,0.7)": "rgba(244,241,234,0.7)",
    'colorMode="dark"': 'colorMode="light"',
}
HEX_RE = re.compile(r"#[0-9A-Fa-f]{6}\b")
changed = []


def write(path: pathlib.Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


# 1. recolour hard-coded values (not the fixtures, which are recorded API data)
skip = {SRC / name for name in FILES}
for path in list(SRC.rglob("*.ts")) + list(SRC.rglob("*.tsx")):
    if path in skip or "fixtures" in path.parts:
        continue
    text = path.read_text(encoding="utf-8")
    new = HEX_RE.sub(lambda m: HEX.get(m.group(0).upper(), m.group(0)), text)
    for old, repl in STRINGS.items():
        new = new.replace(old, repl)
    new = re.sub(r"SERIES_COLORS = \[[^\]]*\]", "SERIES_COLORS = ['#0F766E', '#4F46E5', '#D97706', '#16A34A', '#DB2777', '#78716C']", new)
    new = re.sub(r"SERIES_TEXT = \[[^\]]*\]", "SERIES_TEXT = ['#0F766E', '#4338CA', '#B45309', '#15803D', '#9D174D', '#44403C']", new)
    new = re.sub(r"White border = direct[^<]*?red edges carry a loss",
                 "Dark border = direct · teal = selected node · indigo = its dependency path · red edges carry a loss", new)
    new = re.sub(r"(?:violet|steel-blue) edges are added connections", "indigo edges are added connections", new)
    if new != text:
        write(path, new)
        changed.append(path.relative_to(ROOT).as_posix())

# 2. the recovery card must not be green when nothing recovered (older styling kept it green)
cards = SRC / "results" / "SummaryCards.tsx"
if cards.exists():
    text = cards.read_text(encoding="utf-8")
    if "function recovery(" in text:
        text = re.sub(r"function recovery\(m: SimMetrics\)[^\n]*\{\n.*?\n\}\n\n?", "", text, count=1, flags=re.S)
        text = text.replace("import type { SimMetrics, SimResult } from '../types'", "import type { SimResult } from '../types'")
        text = text.replace("import { amount, hours, score } from './format'", "import { amount, hours, score } from './format'\nimport { recovery } from './recovery'")
        text = text.replace('title="Recovery" value={rec.value} sub={rec.sub} tone="text-ok"', 'title="Recovery" value={rec.value} sub={rec.sub} tone={rec.tone}')
        write(cards, text)
        changed.append("frontend/src/results/SummaryCards.tsx")

# 3. whole files of the new theme
for rel, content in FILES.items():
    write(SRC / rel, content)
    changed.append(f"frontend/src/{rel}")
write(ROOT / "docs" / "theme.md", THEME_DOC)
changed.append("docs/theme.md")

# 4. PDF headings in the same teal
render = ROOT / "backend" / "app" / "reports" / "render.py"
if render.exists():
    text = render.read_text(encoding="utf-8")
    new = text.replace('HexColor("#0E7490")', 'HexColor("#0F766E")').replace('HexColor("#8A5A00")', 'HexColor("#0F766E")')
    if new != text:
        write(render, new)
        changed.append("backend/app/reports/render.py")

print(f"Light theme installed. {len(set(changed))} files written or changed.")
print("Next: cd frontend ; npx tsc -b ; npm test ; npm run build ; then npm run dev")
