# Architecture

```mermaid
flowchart LR
  subgraph Browser["Browser (React 19 + TypeScript + Vite)"]
    UI["Pages: dashboard, environment editor, explorer, scenarios,<br/>results, compare, interventions, sensitivity, reports"]
    PURE["Pure helpers (tested): graph traversal, formatting,<br/>request builders, chart series"]
  end
  subgraph API["FastAPI backend (Python)"]
    MW["Middleware: host check, security headers, CORS,<br/>body limit, rate limit, safe errors"]
    ROUTES["Routers /api: environments, graph, scenarios, simulations,<br/>comparisons, analyses, reports, explanations, dashboard"]
    subgraph ENGINE["Pure engine (no database, no network)"]
      VAL["validation"] --> SIM["simulate: events, propagation, effects, scoring, traces"]
      SIM --> CMP["compare"]
      SIM --> SENS["sensitivity + Monte Carlo (seeded)"]
      SIM --> NARR["narrative: numbered facts and built-in explanations"]
    end
    REP["reports: build, render PDF/JSON/CSV, file storage"]
    AI["assistant: optional AI wording + fact check"]
  end
  DB[("SQLite via SQLAlchemy 2 + Alembic<br/>PostgreSQL-compatible schema")]
  FILES[("backend/storage/reports")]
  EXT["AI provider (optional, server side only)"]
  UI -->|"JSON over /api (Vite proxy in development)"| MW --> ROUTES
  ROUTES --> ENGINE
  ROUTES <--> DB
  ROUTES --> REP --> FILES
  ROUTES --> NARR --> AI -.->|"only numbered facts"| EXT
```

## How a simulation flows

1. The browser asks `POST /api/scenarios/{id}/simulate`. Only a **final** scenario version can run.
2. The router copies the environment's current nodes, edges and the scenario's events into a **snapshot**, and applies the version's interventions to a copy.
3. The pure engine validates the snapshot and solves it step by step. It never touches the database.
4. The snapshot, result, warnings and assumptions are saved in one transaction. A failed run leaves a `failed` row (or nothing, for invalid input) and never changes existing data.
5. Results, comparisons, analyses, reports and explanations are all recomputed from, or built on, these stored rows.

## Design rules that hold everywhere

* **Numbers come only from the engine.** Explanations are written from numbered facts taken from stored results; the optional AI may reword them but its answer is discarded if it uses a number that is not in a fact it cites.
* **Baselines are never modified** by a scenario. Each simulation and analysis keeps a frozen copy of the graph it used.
* **Bounded work:** graph size limits, a work budget in the solver, run limits and a time budget for analyses, request size limits and rate limits.
* **Schema changes only through Alembic migrations.**

## Folder layout

```
backend/app/        config, database, models, schemas, security, envfile, assistant
  api/              one router per area (+ context.py: everything stored about one simulation)
  engine/           validation, events, rules, effects, propagation, scoring, trace, simulate, modifications,
                    compare, sensitivity, narrative
  reports/          build (pure), render (PDF/JSON/CSV), storage (safe files)
  seed/             NEXUS Campus and sample scenarios
backend/tests/      pytest suite (engine, API, security, end-to-end workflow)
backend/scripts/    generators for docs/api.md and docs/database.md
frontend/src/       api, components, pages, graph, results, scenarios, compare, sensitivity, reports
e2e/                Playwright click-through tests (real backend, frontend and browser)
tools/              browser_audit.py (accessibility, responsiveness, JavaScript errors), seed_demo.py
docs/               documentation
```
