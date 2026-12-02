# Final acceptance checklist

States (from the specification): **IT** = Implemented and tested · **INT** = Implemented but not fully tested ·
**PI** = Partially implemented · **NI** = Not implemented.
"Tested" means an automated test or a scripted real-browser check exists and passed in the run recorded in
`docs/test-results.md`. "Manual only" means it was checked by hand in earlier phases but has no automated test.

## A. The 18 acceptance criteria

| # | Criterion | State | Evidence |
|---|---|---|---|
| 1 | Starts with documented instructions | IT | README steps; backend and frontend both started and used in scripted browser runs on a fresh clone |
| 2 | Environments created, edited, saved, reopened | IT | `test_environments_api.py`, `test_workflow.py` (create, validate, reopen); the graph-editor UI itself is manual only |
| 3 | Create and connect nodes | IT (API) / INT (UI) | API tests for nodes/edges and validation; dragging and connecting in the editor is manual only |
| 4 | Scenarios hold multiple validated events | IT | `test_events.py`, `test_scenarios_api.py` |
| 5 | Simulations run through real backend calculations | IT | `test_simulate.py`, `test_campus_engine.py`, `test_simulations_api.py`, `test_workflow.py` (hand-derived 0.724971) |
| 6 | Propagation follows documented rules | IT | `test_effects.py`, `test_propagation.py`; rules in `docs/simulation-model.md` |
| 7 | Direct and indirect effects distinguishable | IT | engine tests; workflow test (1 direct, 2 indirect); results table and graph |
| 8 | Baseline environment unchanged | IT | `test_workflow.py` (graph identical after runs and interventions), `test_modifications.py` |
| 9 | Results can be inspected and explained | IT | traces and node panel (helper and SSR tests, browser runs); explanation tests |
| 10 | Two simulations can be compared | IT | `test_compare.py`, `test_workflow.py` (0.724971 vs 0.454545) |
| 11 | At least one intervention evaluated | IT | `test_modifications.py`, `test_interventions_api.py`, `test_workflow.py` |
| 12 | Dashboard metrics from persistent data | IT (API) / INT (UI) | `test_workflow.py` dashboard assertions; dashboard page passes the browser audit (loads, no errors) |
| 13 | Reports contain actual results | IT | `test_reports_render.py`, `test_phase8_api.py` (JSON equals stored result; PDF inspected visually once) |
| 14 | Invalid inputs give useful errors | IT | validation tests in every API suite, `test_security.py`, `test_workflow.py` |
| 15 | Automated tests cover core calculations | IT | engine suites use small hand-checkable graphs |
| 16 | Interface responsive | IT | browser audit: no sideways scrolling on 15 pages at 1280, 768 and 390 px |
| 17 | No essential workflow depends on fake data or progress | IT | no hard-coded outcomes; results only from the engine; demo data labelled synthetic |
| 18 | Setup, architecture docs and limitations included | IT | README, `docs/architecture.md`, `docs/known-limitations.md` |

## B. Modules A to M

| Module | State | Evidence and gaps |
|---|---|---|
| A. Overview dashboard | IT (data) / INT (UI) | dashboard assertions in `test_workflow.py`; empty states exist; UI manual plus browser audit |
| B. Environment builder | INT | API fully tested; React Flow editor interactions (drag, connect, autosave) manual only |
| C. Dependency explorer | INT | traversal logic unit-tested (`traverse.test.ts`); UI interactions manual only |
| D. Scenario builder | IT (API) / INT (UI) | event, validation and versioning tests; forms manual only |
| E. Simulation engine | IT | steps 1 to 11 of the spec covered by engine and API tests |
| F. Impact analysis | IT | metrics, weighted score, per-category scores; formula documented |
| G. Simulation results | INT | data and formatting tested; graph, tabs and node panel checked in real-browser runs, no click-through suite |
| H. Scenario comparison | IT | `test_compare.py`, `compare.test.ts`; reliability warnings tested |
| I. Intervention planner | IT | modification types and lineage tested; recovery is an event (documented) |
| J. Sensitivity and uncertainty | IT | 38 engine + 24 API tests, recompute check of stored Monte Carlo samples, scripted browser runs |
| K. AI explanation assistant | IT (built-in) / INT (AI) | built-in explainer and the fact check are tested; the AI path was tested with a mock and against the real provider with an invalid key (safe fallback), **never with a successful real answer** |
| L. Reports (PDF, JSON, CSV) | IT | tests for content, CSV formula protection, safe storage, path traversal, orphan cleanup; PDF font limits non-Western scripts |
| M. Scenario library | IT (API) / INT (UI) | search, filters, versions, archive, delete tested via API; UI manual only |

## C. Cross-cutting requirements

| Requirement | State | Evidence and gaps |
|---|---|---|
| Server-side input validation | IT | Pydantic bounds plus engine checks; many 422 tests |
| Safe error messages | IT | `test_security.py` (generic 500, no internals); analysis and report crash tests |
| Request, graph and simulation limits | IT | body limit (declared and streamed), graph and work limits, analysis run and time limits |
| Rate limiting | IT | `test_security.py`; in memory, per process |
| Database transactions, failed runs do not corrupt data | IT | failed-run and rollback tests; migration upgrade, downgrade and re-upgrade checked on a database with rows |
| Secret management | IT | key read from environment or ignored `.env` on the server only; tests assert it never appears in responses or prompts |
| Protected downloads and safe file generation | PI | random server-made names, path confinement, atomic writes tested; **no authentication**, so anyone who can reach the server can download |
| Authentication and ownership | NI | not built; documented local-only restriction (as the specification allows) |
| Long-running analyses with bounds, timeouts, status tracking | PI | run caps, 20 s budget, `completed`/`failed` status; **no background queue** (work runs inside the request) |
| PostgreSQL compatibility | INT | no SQLite-only schema features; never run on PostgreSQL |
| Migrations | IT | 3 migrations; Phase 7 migration verified with existing rows |
| Accessibility | IT (WCAG 2.1 A/AA automated) / PI (manual) | axe-core: 0 violations on 15 pages at 3 widths; no screen-reader or keyboard-only walkthrough by a person |
| Performance and code splitting | IT | entry bundle about 273 kB (was about 985 kB); 500 Monte Carlo runs on the campus take about 0.5 s |
| Frontend tests with React Testing Library | NI | not used; logic is tested with Vitest and views with server-side rendering instead |
| Leaflet geographic view (optional) | NI | not built |
| Time slider on results graph | NI | the graph shows the peak step |
| Setup docs, `.env.example`, diagrams, API docs, test results, demo guide, abstract | IT | `README.md` and `docs/` |

## D. Outstanding work
1. Background job queue for long analyses; authentication before any non-local use.
2. A successful end-to-end check of the AI provider with a real key.
3. Automated click-through tests for the editor and forms; a Windows + Python 3.14 run; PostgreSQL run.
4. A Unicode font for the PDF if non-Western scripts are needed.
