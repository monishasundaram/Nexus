#!/usr/bin/env python3
"""Installs the NEXUS "Obsidian Copper" dark theme (warm charcoal, copper accent, no blue).

Run from the repository root (the folder that contains `frontend` and `backend`):

    python apply_dark_theme.py

It works whichever theme you have now: the original navy one, the tactical one, or the Warm Paper light one.
Only `frontend/src`, `docs/theme.md` and one PDF heading colour are touched. Commit your current state first
(`git add -A` then `git commit -m "before dark theme"`); to undo, run `git checkout .` in the repository root.
"""
import pathlib
import re
import sys

ROOT = pathlib.Path.cwd()
SRC = ROOT / "frontend" / "src"
CSS = SRC / "index.css"
if not CSS.exists():
    sys.exit("Run this from the repository root (the folder that contains 'frontend' and 'backend').")
css_now = CSS.read_text(encoding="utf-8")
if "Obsidian Copper theme (dark)" in css_now:
    sys.exit("The dark theme is already installed. Nothing to do.")
BASE = "light" if "Warm Paper theme (light)" in css_now else "tactical" if "Tactical Workstation" in css_now else "navy"

FILES = {
    'index.css': r'''@import "tailwindcss";

/*
  Obsidian Copper theme (dark).
  Warm charcoal (brown-black, never blue), soft cards with gentle shadows, serif headings, copper accent, lilac secondary.
  Same typography and rounded shapes as the Warm Paper light theme.
  Text colours keep at least 4.5:1 contrast on every panel and tint (checked by tools/browser_audit.py).
*/
@theme {
  --color-navy: #141211;      /* page */
  --color-surface: #1A1715;   /* sidebar, top bar, section wrappers */
  --color-card: #221E1B;      /* panels */
  --color-field: #151311;     /* inputs: slightly inset */
  --color-steel: #3A332E;     /* panel borders */
  --color-line: #8A8077;      /* input and button outlines */
  --color-accent: #EBA574;    /* copper */
  --color-onaccent: #1A1210;  /* text on copper buttons */
  --color-plasma: #B8A4F5;    /* lilac */
  --color-danger: #FA8E8E;
  --color-warn: #EAB308;
  --color-ok: #4ADE80;

  /* warm text scale (slate-100 = brightest) */
  --color-slate-100: #F1ECE4;
  --color-slate-200: #E3DDD3;
  --color-slate-300: #C9C1B6;
  --color-slate-400: #A89F94;
  --color-slate-500: #9A9185;

  --color-red-400: #FCA5A5;
  --color-sky-300: #CFC2FB;
  --color-violet-300: #CFC2FB;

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
  background-image: radial-gradient(1100px 520px at 100% -8%, rgba(235, 165, 116, 0.08), transparent 62%);
  background-attachment: fixed;
  color: #F1ECE4;
  font-family: var(--font-sans);
  font-variant-numeric: tabular-nums;
}

h1, h2, h3 {
  font-family: var(--font-serif);
  font-weight: 700;
  letter-spacing: -0.01em;
}

/* Panels: soft charcoal with a faint top highlight and deep shadow */
.bg-card {
  border-color: var(--color-steel);
  box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.04), 0 10px 24px -14px rgba(0, 0, 0, 0.7);
}

:focus-visible {
  outline: 2px solid var(--color-accent);
  outline-offset: 2px;
}

* {
  scrollbar-width: thin;
  scrollbar-color: #5A5048 #1A1715;
}

/* React Flow controls and minimap, matched to the panels */
.react-flow__controls {
  box-shadow: none;
  border: 1px solid var(--color-steel);
}
.react-flow__controls-button {
  background: var(--color-surface);
  border-bottom: 1px solid var(--color-steel);
  fill: #C9C1B6;
  color: #C9C1B6;
}
.react-flow__controls-button:hover {
  background: var(--color-card);
  fill: var(--color-accent);
}
.react-flow__attribution {
  background: transparent !important;
  opacity: 0.6;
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
  'rounded-md border border-line bg-surface px-3 py-1.5 text-sm font-medium text-slate-100 shadow-sm ' +
  'hover:border-accent hover:text-accent disabled:opacity-50 disabled:hover:border-line disabled:hover:text-slate-100'
export const btnPrimary =
  'rounded-md bg-accent px-3 py-1.5 text-sm font-semibold text-onaccent shadow-sm hover:brightness-110 disabled:opacity-50'
export const btnDanger =
  'rounded-md border border-danger/50 bg-surface px-3 py-1.5 text-sm font-medium text-red-400 hover:bg-danger/10'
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

// Node colours, tuned for a warm charcoal background. Category hues stay clearly different from each other.
export const CATEGORY_COLORS: Record<Category, string> = {
  building: '#6EA8FE', road: '#A8A29E', electricity: '#F2C94C', water: '#38BDF8',
  drainage: '#2DD4BF', transport: '#C79B6D', communication: '#F472B6', generic: '#9CA3AF',
}

export const STATE_COLORS: Record<State, string> = {
  operational: '#4ADE80', degraded: '#F2B63D', failed: '#F87171', maintenance: '#9D8DF1',
}

export const MARK_COLORS = {
  selected: '#F5F0E8', upstream: '#B8A4F5', downstream: '#EBA574', issue: '#F2B63D',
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

THEME_DOC = r'''# Theme: Obsidian Copper (dark)

A dark theme that is warm instead of blue: charcoal (brown-black) panels with soft shadows, serif headings, a copper accent and lilac as the secondary colour.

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
| Page / sidebar / panel / input | `#141211` / `#1A1715` / `#221E1B` / `#151311` |
| Text | `#F1ECE4`, muted `#A89F94` |
| Accent (copper) | `#EBA574` |
| Secondary (lilac) | `#B8A4F5` |
| OK / warning / failure | `#4ADE80` / `#EAB308` / `#FA8E8E` |

Graph states: operational green, degraded gold, failed red, maintenance violet. Node categories keep clearly different hues so the graph stays readable.

## Rules that keep it usable
* Text colours keep at least 4.5:1 contrast on panels and on every tinted badge. `tools/browser_audit.py` checks every page against WCAG 2.1 A/AA.
* Colour never carries meaning alone: states also have words. The recovery card is green only when service returns, orange when it does not.
* The status light in the top bar reports only what the real `/api/health` call returned.
* The report PDF stays a white, print-friendly page with copper-brown headings.

## Changing it
Edit the `@theme` block in `index.css`, then the colour tables listed above. Fonts are system fonts (Segoe UI, with a serif for headings), so nothing is downloaded.
'''

# The same hex value means different things in different themes, so each starting theme has its own table.
COMMON = {"#64748B": "#8A8077", "#94A3B8": "#A89F94", "#CBD5E1": "#D6CEC3", "#22C55E": "#4ADE80", "#EF4444": "#F87171", "#F87171": "#F87171",
          "#F472B6": "#F472B6", "#86EFAC": "#86EFAC", "#F9A8D4": "#F9A8D4"}
HEX = {
    "navy": {**COMMON, "#22D3EE": "#EBA574", "#8B5CF6": "#B8A4F5", "#C4B5FD": "#CFC2FB", "#67E8F9": "#EBA574", "#FCD34D": "#F7CF76",
             "#F59E0B": "#F2B63D", "#243049": "#3A332E", "#111827": "#221E1B", "#182235": "#221E1B", "#FFFFFF": "#F5F0E8"},
    "tactical": {**COMMON, "#FFC107": "#EBA574", "#7FA6C9": "#B8A4F5", "#BBD0E6": "#CFC2FB", "#FFE082": "#EBA574", "#FDBA74": "#F7CF76",
                 "#FB923C": "#F2B63D", "#2F383F": "#3A332E", "#14181B": "#221E1B", "#1B2024": "#221E1B", "#FFFFFF": "#F5F0E8"},
    "light": {"#64748B": "#8A8077", "#0F766E": "#EBA574", "#4F46E5": "#B8A4F5", "#4338CA": "#CFC2FB", "#B45309": "#F2B63D", "#D97706": "#F2B63D",
              "#E1DBCF": "#3A332E", "#FFFFFF": "#221E1B", "#1C1917": "#F5F0E8", "#78716C": "#A89F94", "#44403C": "#D6CEC3",
              "#16A34A": "#4ADE80", "#DC2626": "#F87171", "#DB2777": "#F472B6", "#15803D": "#86EFAC", "#9D174D": "#F9A8D4"},
}[BASE]
STRINGS = {
    "rgba(11,16,32,0.7)": "rgba(20,18,17,0.7)", "rgba(13,15,16,0.7)": "rgba(20,18,17,0.7)", "rgba(244,241,234,0.7)": "rgba(20,18,17,0.7)",
    "rgba(28,25,23,0.22)": "rgba(255,255,255,0.14)", 'colorMode="light"': 'colorMode="dark"',
}
HEX_RE = re.compile(r"#[0-9A-Fa-f]{6}\b")
changed = []


def write(path: pathlib.Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


skip = {SRC / name for name in FILES}
for path in list(SRC.rglob("*.ts")) + list(SRC.rglob("*.tsx")):
    if path in skip or "fixtures" in path.parts:
        continue
    text = path.read_text(encoding="utf-8")
    new = HEX_RE.sub(lambda m: HEX.get(m.group(0).upper(), m.group(0)), text)
    for old, repl in STRINGS.items():
        new = new.replace(old, repl)
    new = re.sub(r"SERIES_COLORS = \[[^\]]*\]", "SERIES_COLORS = ['#EBA574', '#B8A4F5', '#F2B63D', '#4ADE80', '#F472B6', '#A8A29E']", new)
    new = re.sub(r"SERIES_TEXT = \[[^\]]*\]", "SERIES_TEXT = ['#EBA574', '#D5C9FB', '#F7CF76', '#86EFAC', '#F9A8D4', '#D6CEC3']", new)
    new = re.sub(r"(?:White|Dark) border = direct[^<]*?red edges carry a loss",
                 "White border = direct · copper/lilac = selected node and its trace · red edges carry a loss", new)
    new = re.sub(r"(?:violet|steel-blue|indigo) edges are added connections", "lilac edges are added connections", new)
    if new != text:
        write(path, new)
        changed.append(path.relative_to(ROOT).as_posix())

# the recovery card must not be green when nothing recovered (the original styling kept it green)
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

for rel, content in FILES.items():
    write(SRC / rel, content)
    changed.append(f"frontend/src/{rel}")
write(ROOT / "docs" / "theme.md", THEME_DOC)
changed.append("docs/theme.md")

render = ROOT / "backend" / "app" / "reports" / "render.py"
if render.exists():
    text = render.read_text(encoding="utf-8")
    new = text
    for old in ("#0E7490", "#8A5A00", "#0F766E"):
        new = new.replace(f'HexColor("{old}")', 'HexColor("#9A4F1E")')
    if new != text:
        write(render, new)
        changed.append("backend/app/reports/render.py")

print(f"Dark theme installed (started from the {BASE} theme). {len(set(changed))} files written or changed.")
print("Next: cd frontend ; npx tsc -b ; npm test ; npm run build ; then npm run dev")
