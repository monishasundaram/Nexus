# Test results

Recorded 2026-12-01 from a full run on a fresh clone of the repository with Phase 9 applied.
Environment: Linux, Python 3.12, Node 22. **Not covered:** Windows, Python 3.14, PostgreSQL.

| Check | Result |
|---|---|
| `pytest -q` (backend and engine) | **307 passed**, 0 failed |
| `npx tsc -b` | no errors |
| `npm test` (Vitest) | **87 passed**, 0 failed (11 files) |
| `npx oxlint` | 0 warnings, 0 errors |
| `npm run build` | succeeds; entry chunk 273 kB (87 kB gzip), pages load on demand |
| `tools/browser_audit.py` | 15 pages at 1280, 768 and 390 px: **0 accessibility violations** (axe-core, WCAG 2.1 A/AA), **no sideways scrolling**, **no JavaScript errors** |
| Migrations | upgrade to head, downgrade one step and upgrade again verified on a database holding real rows (Phase 7 migration) |

## Backend tests by file
| File | Tests | What it covers |
|---|---|---|
| test_validation | 11 | graph validation |
| test_environments_api | 12 | environment, node and edge API |
| test_events | 22 | event types and scenario validation |
| test_scenarios_api | 15 | scenarios, versions, library |
| test_effects, test_propagation | 12, 23 | calculation rules, cycles, recovery |
| test_simulate, test_campus_engine, test_simulations_api | 12, 12, 13 | engine end to end, NEXUS Campus numbers, simulation API |
| test_modifications, test_interventions_api | 12, 11 | interventions |
| test_compare | 10 | comparison engine |
| test_sensitivity, test_analyses_api | 38, 24 | sweeps, Monte Carlo, analyses API |
| test_narrative, test_assistant, test_reports_render, test_phase8_api | 12, 16, 9, 20 | explanations, AI fact check, reports, report and explanation API |
| test_security | 19 | headers, host check, size and rate limits, safe errors, CORS |
| test_envfile | 3 | `.env` reader |
| test_workflow | 1 | the whole product end to end on a hand-checkable graph |
| **Total** | **307** | |

## Frontend tests by file
compare 8, nav 2, graph traversal 4, report helpers 7, report and explanation views 7, result formatting 12, result graph data 5,
scenario drafts 6, interventions 9, sensitivity helpers 20, sensitivity views 7 = **87**. The "views" tests render the real
components to HTML with real API responses captured from the backend, and check that every response field the types promise exists.

## Faults found and fixed while testing Phase 9
* A streamed (chunked) oversized request body was answered `400` instead of `413`, and a route could in principle have run before the limit applied. Bodies without a declared length are now buffered up to the limit first.
* The generic `500` response lacked security headers (the error handler sits outside the middleware).
* The `.env` reader accepted variable names beginning with a digit.
* The audit found low-contrast text (grey, violet and red on dark cards) on every page and scroll areas that a keyboard could not reach; both fixed and re-audited.
* `backend/.env.example` existed but nothing read a `.env` file; a loader was added.

## Raw audit output
```
checked 15 pages at 1280px
checked 15 pages at 768px
checked 15 pages at 390px
No accessibility violations, no sideways scrolling, no JavaScript errors.
exit 0
```

## Phase 1 (2.0 foundation): PostgreSQL run, recorded in a sandbox (Linux, Python 3.12, PostgreSQL 16.16)
| Check | Result |
|---|---|
| Baseline before changes | 307 backend passed, 93 frontend passed, `tsc` and `oxlint` clean, build succeeds, head `49854dc67105` |
| `pytest -q` on SQLite | 307 passed |
| `pytest -q` on PostgreSQL 16 (`TEST_DATABASE_URL`, psycopg2) | 307 passed; traffic confirmed on the server (commit counter 7 to 467 in a partial run) |
| Migrations on PostgreSQL | upgrade, downgrade one, re-upgrade verified with 21 nodes and 50 edges present before and after |
| Not run | GitHub Actions itself, Windows |

Faults found: the first PostgreSQL run only looked green because the test fixture always used in-memory SQLite, so a database
URL had no effect. Once the fixture honoured `TEST_DATABASE_URL`, the run hung: some tests take a session from the dependency
override and never close it, and PostgreSQL then blocks `DROP TABLE` on its open transaction. The fixture now closes every
session it handed out. No application code needed to change.

### Phase 1, browser tests (same sandbox; Chromium 131, SQLite)
| Check | Result |
|---|---|
| `tools/browser_audit.py` on seeded demo data (`tools/seed_demo.py`) | 15 pages at 1280, 768 and 390 px: no accessibility violations, no sideways scrolling, no JavaScript errors |
| `pytest e2e` | **13 passed**, three full runs in a row (about 40 s each) |
| Reference result through the UI | Primary electricity supply failure: **14 of 21 affected, 1 direct, 13 indirect, impact score 0.455** (stored 0.45522) |
| Hand-worked chain (A feeds B, required, strength 1; A fails) | 2 of 2 affected, score exactly 1.000 |
| Generator capacity sweep 0 to 1200 on the primary failure | largest score step between 600 and 800 (change -0.131), as in the 1.0 reference |
| Reports | PDF starts with `%PDF`; JSON score equals the stored score; CSV has one row per node plus a header |
| Mutation check | with connecting disabled, and with "Cancel" ignored on delete, exactly the two matching tests failed |

Faults found in my own tests, none in the application: a wrong URL pattern, a wrong response field, a misremembered score constant, a test that
assumed an empty database (the app correctly answers 409 when the demo is loaded twice; each test module now gets its own database), and one
failure of the connect test in a full run that I could not reproduce in 16 further runs, with and without CPU load. The drag now waits for the
node handles to stop moving, and any failing e2e test saves a screenshot to `e2e/artifacts/`. If that test fails again, the screenshot is the evidence.
