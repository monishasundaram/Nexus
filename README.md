<div align="center">

# NEXUS: The What-If Engine

**Change One Thing. Discover Everything That Follows.**

A what-if simulation platform for infrastructure. Build a dependency graph, break something, and see exactly what else fails, and why.

[![Python](https://img.shields.io/badge/Python-3.12%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-backend-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/React-19-61DAFB?logo=react&logoColor=black)](https://react.dev/)
[![TypeScript](https://img.shields.io/badge/TypeScript-strict-3178C6?logo=typescript&logoColor=white)](https://www.typescriptlang.org/)
[![SQLite](https://img.shields.io/badge/SQLite-Alembic-003B57?logo=sqlite&logoColor=white)](https://www.sqlite.org/)
![Tests](https://img.shields.io/badge/tests-300%2B%20backend%20%7C%2085%2B%20frontend-2EA043)
![Accessibility](https://img.shields.io/badge/WCAG%202.1%20AA-0%20violations-2EA043)
![Model](https://img.shields.io/badge/model-educational%20%7C%20synthetic%20data-orange)

<img src="docs/images/results.png" alt="NEXUS simulation result: a primary grid failure on the NEXUS Campus, with 14 of 21 nodes affected" width="900">

</div>

> **Honesty note.** NEXUS is a teaching and exploration tool that works on synthetic or user-entered data. It is **not** a validated forecaster and **not** an engineering digital twin. The impact score is a *modelled index*, never a probability. Every screen that shows results also shows the assumptions and limits behind them.

---

## Contents

1. [What NEXUS is](#what-nexus-is)
2. [Features](#features)
3. [Screenshots](#screenshots)
4. [Quick start](#quick-start)
5. [Your first five minutes](#your-first-five-minutes)
6. [How it works](#how-it-works)
7. [Configuration](#configuration)
8. [Reports and explanations](#reports-and-explanations)
9. [Testing and quality](#testing-and-quality)
10. [API](#api)
11. [Project structure](#project-structure)
12. [Security and limitations](#security-and-limitations)
13. [Troubleshooting](#troubleshooting)
14. [Documentation index](#documentation-index)
15. [Development notes](#development-notes)
16. [Roadmap](#roadmap)

---

## What NEXUS is

Infrastructure fails in chains: a power cut stops a pump, the pump stops the water tank, the tank leaves a building dry. NEXUS lets you model that chain and ask questions such as:

* What happens if the primary electricity supply fails?
* What if water availability drops by 50%?
* Which buildings are only *indirectly* affected, and through which path?
* Which intervention reduces the modelled impact most, and by how much?
* How sensitive is the answer to a capacity or a dependency I am unsure about?

It is a **simulator, not a chatbot**. Results come from explicit, deterministic, tested calculations. The optional AI assistant can only reword an explanation; it can never supply a number.

The included demo is **NEXUS Campus**, a synthetic college campus with 21 nodes and 50 connections (grid, backup generator, water, network, drainage, roads, buildings).

## Features

| Area | What you can do |
|---|---|
| **Model** | Build environments on an interactive graph (drag, connect, search, validate, autosave). Explore upstream and downstream dependencies and a structural ranking of important nodes. |
| **Scenarios** | Events: failure, capacity reduction, road closure, resource shortage, maintenance, recovery, and several at once. Drafts, final versions, new versions, duplicate, archive. |
| **Simulation** | Deterministic steady-state solver per time step, with required, partial and backup dependencies, resource quantities, cycles and recovery. Direct vs indirect effects and a dependency trace for every affected node. |
| **Improve and compare** | Intervention planner (backup supply, more capacity, less demand, new connections) saved as scenario versions. Side-by-side comparison with reliability warnings and "why" explanations. It never declares a universal winner. |
| **Uncertainty** | One-at-a-time sensitivity sweeps and seeded Monte Carlo with distributions you choose. The distributions are labelled as assumptions, not probabilities. |
| **Output** | Reports as PDF, JSON and CSV. Built-in explanations that cite numbered facts, plus optional AI wording that is fact-checked. |
| **Quality** | Server-side validation, request and rate limits, safe errors, transactions, a frozen baseline snapshot for every run, keyboard-accessible and responsive UI. |

## Screenshots

<table>
  <tr>
    <td width="50%"><img src="docs/images/dashboard.png" alt="Dashboard"><br><sub><b>Dashboard.</b> Every figure comes from stored data.</sub></td>
    <td width="50%"><img src="docs/images/editor.png" alt="Environment editor"><br><sub><b>Environment editor.</b> Dependency graph of NEXUS Campus.</sub></td>
  </tr>
  <tr>
    <td><img src="docs/images/compare.png" alt="Scenario comparison"><br><sub><b>Comparison.</b> Raw and adjusted scores, with reliability notes.</sub></td>
    <td><img src="docs/images/sensitivity.png" alt="Sensitivity sweep"><br><sub><b>Sensitivity.</b> Generator capacity against impact score.</sub></td>
  </tr>
  <tr>
    <td><img src="docs/images/explain.png" alt="Explanation with cited facts"><br><sub><b>Explanations.</b> Every sentence cites a numbered fact.</sub></td>
    <td><img src="docs/images/report.png" alt="Report preview"><br><sub><b>Reports.</b> Preview, then download PDF, JSON or CSV.</sub></td>
  </tr>
</table>

<sub>Screenshots show the dark "Obsidian Copper" theme. The look is defined in [`docs/theme.md`](docs/theme.md).</sub>

---

## Quick start

### Requirements

| Tool | Version |
|---|---|
| Python | 3.12 or newer |
| Node.js | 22.12 or newer (or 20.19+), with npm |
| Git | optional |

Developed on Windows and verified on Linux. No paid service, account or API key is needed to run the application.

### 1. Backend

Open a terminal in the project folder.

**Windows (PowerShell)**

```powershell
cd backend
python -m venv .venv                 # first time only
.venv\Scripts\Activate.ps1           # your prompt should now start with (.venv)
pip install -r requirements.txt      # first time, and after updates
alembic upgrade head                 # creates or updates the database. Run it BEFORE starting the server
uvicorn app.main:app --reload
```

**macOS / Linux**

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload
```

The API is now at **http://127.0.0.1:8000** and its interactive documentation is at **http://127.0.0.1:8000/docs**. Leave this terminal running.

> If PowerShell refuses to run `Activate.ps1`, run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once and try again.

### 2. Frontend

Open a **second** terminal.

```bash
cd frontend
npm install        # first time, and after updates
npm run dev
```

Open **http://localhost:5173**. The dev server forwards `/api` to the backend automatically.

### Stopping

Press `Ctrl + C` in each terminal. Your data stays in `backend/nexus.db`.

---

## Your first five minutes

1. **Environments** → **Load NEXUS Campus demo**. Open it to see the dependency graph.
2. **Scenarios** → select the campus → **Add sample scenarios** (four final scenarios, labelled as simulated demonstrations).
3. Open **Primary electricity supply failure** → **Run simulation**.

You should see:

| Metric | Expected |
|---|---|
| Affected nodes | **14 of 21** (1 direct, 13 indirect) |
| Failed / degraded | **1 / 13** |
| Impact score | **0.455** (a modelled index from 0 to 1) |
| Unserved electricity | **470 kW** |

Click **Main Substation**: its service level drops **100% → 41%** because only the 400 kW backup generator (connection strength 0.8) still feeds it, which is 320 kW of the 790 kW wanted.

Then try the interesting part: raise the generator to **1000 kW** in a new intervention version and compare. The score falls from **0.455 to 0.065**, and the shortfall disappears at about **987.5 kW** (790 ÷ 0.8). The full walk-through, including sensitivity and reports, is in [`docs/demo-guide.md`](docs/demo-guide.md).

---

## How it works

### The model

* An environment is a **directed graph**. An edge **A → B** means *A supplies B* (B depends on A).
* Three relationship types: **required** (a bottleneck), **partial** (losses multiply) and **backup** (adds supply). Edges between nodes of the same resource carry quantities (kW, kL/day).
* Each time step, which starts at every event start or end, is solved to a **steady state**. Cycles are solved by bounded iteration and reported if they do not converge.
* The **impact score** is the importance-weighted loss of service level compared with the baseline:

```text
impact = Σ w · max(0, L_baseline − L_scenario)  /  Σ w · L_baseline        (0 to 1, w = node importance)
```

* The model is **deterministic**: identical inputs and model version give identical results. Monte Carlo is the only random part, and it is seeded and reproducible.

The full rules are in [`docs/simulation-model.md`](docs/simulation-model.md), [`docs/graph-conventions.md`](docs/graph-conventions.md) and [`docs/event-rules.md`](docs/event-rules.md).

### Architecture

```mermaid
flowchart LR
  subgraph Browser["Browser: React 19, TypeScript, Vite"]
    UI["Pages and charts"]
  end
  subgraph API["Backend: FastAPI"]
    MW["Middleware: host check, headers, limits"]
    ROUTES["Routers under /api"]
    ENGINE["Pure engine: validation, solver, scoring,<br/>compare, sensitivity, narrative"]
    REPORTS["Reports: PDF, JSON, CSV"]
    AI["Optional AI wording + fact check"]
  end
  DB[("SQLite via SQLAlchemy and Alembic")]
  FILES[("Report files")]
  EXT["AI provider (optional)"]
  UI -->|"JSON over /api"| MW --> ROUTES
  ROUTES --> ENGINE
  ROUTES <--> DB
  ROUTES --> REPORTS --> FILES
  ROUTES --> AI -.->|"numbered facts only"| EXT
```

### One simulation, step by step

1. The browser asks `POST /api/scenarios/{id}/simulate`. Only a **final** scenario version can run.
2. The server copies the environment's nodes, edges and the scenario's events into a **snapshot**, and applies any interventions to a *copy*.
3. The pure engine validates and solves it. It never touches the database.
4. The snapshot, results, warnings and assumptions are saved in **one transaction**. Invalid input saves nothing; a failed run never corrupts existing data.
5. Results, comparisons, analyses, reports and explanations are all built from these stored rows.

The baseline environment is **never modified** by a scenario, and every simulation stays linked to the exact scenario version and snapshot that produced it.

---

## Configuration

Everything is optional. To change a setting, copy [`backend/.env.example`](backend/.env.example) to `backend/.env` and edit it (git ignores that file), or set a normal environment variable. Real environment variables win over the file.

| Setting | Default | Purpose |
|---|---|---|
| `DATABASE_URL` | `sqlite:///./nexus.db` | Database location |
| `REPORTS_DIR` | `backend/storage/reports` | Where generated reports are stored |
| `ANTHROPIC_API_KEY` | none | Turns on the optional AI explanations (stays on the server) |
| `NEXUS_AI_MODEL` | `claude-sonnet-5-5` | Model used for AI explanations |
| `NEXUS_ALLOWED_HOSTS` | `localhost,127.0.0.1` | Host names the server answers to |
| `NEXUS_CORS_ORIGINS` | `http://localhost:5173,http://127.0.0.1:5173` | Browser origins allowed to call the API |
| `NEXUS_MAX_BODY_BYTES` | `2000000` | Largest accepted request body |
| `NEXUS_HEAVY_LIMIT_PER_MINUTE` | `60` | Simulations, analyses, reports and explanations per client per minute |

## Reports and explanations

**Reports.** The **Reports** page builds a preview from the stored results of one completed simulation: events, metrics, affected nodes, dependency traces, any comparison and sensitivity analysis on the same scenario version, warnings, methodology and limitations. Download it as **PDF**, **JSON** or **CSV** (one row per node). Files are saved on the server exactly as downloaded.

**Explanations.** On a result page, **Explain this result** answers seven built-in questions (summary, why a node was affected, main chains, a comparison, sensitive assumptions, scenarios to test next, model limitations) with **no AI and no key**. Each answer is written from numbered facts taken from the stored results, and each sentence shows which fact it came from.

**Optional AI.** Set `ANTHROPIC_API_KEY` before starting the backend:

```powershell
$env:ANTHROPIC_API_KEY = "your-key"      # PowerShell
uvicorn app.main:app --reload
```

The model receives *only* the numbered facts. Its answer is discarded, and the built-in explanation shown instead, if it cites no fact or uses a number that is not in a fact it cites. Details are in [`docs/reports-and-explanations.md`](docs/reports-and-explanations.md).

## Testing and quality

```powershell
# Backend and engine (virtual environment active, from backend/)
pytest -q

# Frontend (from frontend/)
npx tsc -b          # type check
npm test            # unit and view tests
npx oxlint          # lint
npm run build       # production build
```

| Layer | What is covered |
|---|---|
| Engine | Hand-checkable small graphs for every rule: capacity reduction, propagation, direct vs indirect, multiple events, recovery, cycles, determinism, baseline immutability, scoring |
| API | Validation, versioning, interventions, comparisons, sensitivity (including a recompute check of every stored Monte Carlo sample), reports, explanations |
| Security | Headers, host check, body and rate limits, safe errors, path traversal, CSV formula injection, key never leaking |
| End to end | One test walks the whole product on a graph with answers worked out by hand |
| Browser | `tools/browser_audit.py` checks every page for WCAG 2.1 A/AA violations, sideways scrolling and JavaScript errors at 1280, 768 and 390 px |

The last full results are recorded in [`docs/test-results.md`](docs/test-results.md). The browser audit needs `playwright` and `axe-core`; setup steps are at the top of [`tools/browser_audit.py`](tools/browser_audit.py).

## API

Interactive documentation is at **http://127.0.0.1:8000/docs** while the backend runs. A generated reference of all 54 endpoints is in [`docs/api.md`](docs/api.md).

```powershell
Invoke-RestMethod http://127.0.0.1:8000/api/health
# status database  model_version
# ------ --------  -------------
# ok     connected 1.0.0
```

Errors are `{"detail": "..."}`: `404` not found, `409` conflict or locked (for example a draft scenario cannot run), `413` body too large, `422` invalid input, `429` too many heavy requests, `500` generic failure with details only in the server log.

## Project structure

```text
nexus/
├── backend/
│   ├── app/
│   │   ├── api/            routers: environments, graph, scenarios, simulations, comparisons,
│   │   │                   analyses, reports, explanations, dashboard, health
│   │   ├── engine/         pure engine: validation, events, effects, propagation, scoring, trace,
│   │   │                   simulate, modifications, compare, sensitivity, narrative
│   │   ├── reports/        report building (pure), PDF/JSON/CSV rendering, safe file storage
│   │   ├── seed/           NEXUS Campus and the sample scenarios
│   │   └── config.py  database.py  models.py  schemas.py  security.py  assistant.py  envfile.py  main.py
│   ├── migrations/         Alembic migrations
│   ├── scripts/            generators for docs/api.md and docs/database.md
│   └── tests/              pytest suite
├── frontend/src/
│   ├── api/  components/  pages/  graph/  results/  scenarios/  compare/  sensitivity/  reports/
├── tools/                  browser_audit.py
└── docs/                   documentation and images
```

The database schema (12 tables) is drawn in [`docs/database.md`](docs/database.md) and the component diagram in [`docs/architecture.md`](docs/architecture.md).

## Security and limitations

NEXUS has **no user accounts**. It is built for one person or a controlled network, so please do not expose it to the internet as it is. What it does provide:

* Only allowed Host names are served (protection against DNS rebinding), with a request-size limit and a rate limit on heavy endpoints.
* Security headers on every response, restricted CORS, and generic error messages (no internals, no tracebacks).
* Server-side validation of every input, database transactions, run limits and time budgets for analyses.
* Report files get random server-made names, are written atomically, and cannot be read from outside their folder. CSV cells that look like spreadsheet formulas are neutralised.
* The AI key is read on the server only and is never sent to the browser or into a prompt.

Honest limits (the full list is in [`docs/known-limitations.md`](docs/known-limitations.md)):

* Educational model: no physics, no human behaviour, no cost or feasibility.
* Analyses and reports run inside the request (20 second budget); there is no background job queue.
* SQLite only in practice; it has never been run on PostgreSQL.
* The PDF uses a built-in font covering Western European text; other scripts show as `?` in the PDF (JSON and CSV keep every character).
* The graph editor and forms have no automated click-through tests.

The requirement-by-requirement status is in [`docs/acceptance-checklist.md`](docs/acceptance-checklist.md).

## Troubleshooting

| Symptom | Fix |
|---|---|
| `ModuleNotFoundError` (for example `networkx`) | The virtual environment is not active. Run `.venv\Scripts\Activate.ps1`; the prompt should start with `(.venv)`. |
| `Activate.ps1 cannot be loaded` | Run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once. |
| A page says a table or column is missing | Run `alembic upgrade head` in `backend`, then restart the server. |
| `Invalid host header` | Open the app as `localhost` or `127.0.0.1`, or add the name to `NEXUS_ALLOWED_HOSTS`. |
| The page loads but shows "Backend offline" | The backend is not running, or it is not on port 8000. Start it as in step 1. |
| `429 Too many heavy requests` | Wait a minute or raise `NEXUS_HEAVY_LIMIT_PER_MINUTE`. |
| Changes to `.env` have no effect | Restart the backend. It reads the file only at start-up. |
| PDF shows `?` for some letters | Built-in PDF font limit. Use the JSON or CSV report for non-Western text. |
| `npm run dev` fails to start | Check `node --version` (22.12+ or 20.19+), then run `npm install` again. |

## Documentation index

| File | Contents |
|---|---|
| [`docs/demo-guide.md`](docs/demo-guide.md) | Step-by-step demonstration with the numbers you should see |
| [`docs/architecture.md`](docs/architecture.md) | Components, data flow, design rules |
| [`docs/database.md`](docs/database.md) | ER diagram (generated from the models) |
| [`docs/api.md`](docs/api.md) | API reference (generated from the application) |
| [`docs/simulation-model.md`](docs/simulation-model.md), [`graph-conventions.md`](docs/graph-conventions.md), [`event-rules.md`](docs/event-rules.md) | The calculation rules |
| [`docs/interventions-and-comparison.md`](docs/interventions-and-comparison.md) | Interventions and comparison |
| [`docs/sensitivity-analysis.md`](docs/sensitivity-analysis.md) | Sweeps and Monte Carlo |
| [`docs/reports-and-explanations.md`](docs/reports-and-explanations.md) | Reports and the explanation assistant |
| [`docs/theme.md`](docs/theme.md) | Colours, fonts and where they are defined |
| [`docs/test-results.md`](docs/test-results.md) | Actual results of the last full test run |
| [`docs/known-limitations.md`](docs/known-limitations.md) | What NEXUS does not do |
| [`docs/acceptance-checklist.md`](docs/acceptance-checklist.md) | Every requirement with its status and evidence |
| [`docs/project-abstract.md`](docs/project-abstract.md) | Abstract and presentation outline |

## Development notes

* **Change the database:** edit `backend/app/models.py`, then `alembic revision --autogenerate -m "describe the change"` and `alembic upgrade head`. Add new columns as nullable so existing rows survive.
* **Regenerate generated docs** (from `backend/`, virtual environment active): `python scripts/export_api_docs.py` and `python scripts/export_er.py`.
* **Frontend conventions:** strict TypeScript (unused variables are build errors), `import type` for types, no enums, Tailwind v4 theme tokens in `frontend/src/index.css`.
* **Where numbers may come from:** only the engine in `backend/app/engine`. Nothing in the interface, the reports or the explanations invents a value.

## Roadmap

Not built yet, and listed honestly: a background job queue for long analyses, user accounts, a geographic map view, a time slider on the results graph, events that target nodes added by an intervention, a Unicode font for PDF reports, and a run against PostgreSQL.

---

<div align="center">
<sub>NEXUS: The What-If Engine. An educational simulation project. Synthetic data, transparent calculations.</sub>
</div>
