<div align="center">

# NEXUS: The What-If Engine

**Change one thing. See everything that follows.**

Build a dependency graph of your infrastructure, break something, and see exactly what else fails, and why.

[![Python](https://img.shields.io/badge/Python-3.12%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-backend-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/React-19-61DAFB?logo=react&logoColor=black)](https://react.dev/)
[![TypeScript](https://img.shields.io/badge/TypeScript-strict-3178C6?logo=typescript&logoColor=white)](https://www.typescriptlang.org/)
[![SQLite](https://img.shields.io/badge/SQLite-Alembic-003B57?logo=sqlite&logoColor=white)](https://www.sqlite.org/)
![Tests](https://img.shields.io/badge/tests-300%2B%20backend%20%7C%2085%2B%20frontend-2EA043)
![Accessibility](https://img.shields.io/badge/WCAG%202.1%20AA-0%20violations-2EA043)
![Data](https://img.shields.io/badge/data-synthetic%20%7C%20educational-orange)

<img src="docs/images/results.png" alt="NEXUS simulation result: a primary grid failure on the NEXUS Campus, with 14 of 21 nodes affected" width="900">

[Quick start](#quick-start) · [First five minutes](#your-first-five-minutes) · [How it works](#how-it-works) · [API](#api) · [Docs](#documentation)

</div>

> [!IMPORTANT]
> NEXUS is a teaching and exploration tool that runs on synthetic or user-entered data. It is **not** a validated forecaster and **not** an engineering digital twin. The impact score is a *modelled index*, never a probability, and every results screen shows the assumptions and limits behind it.

---

## What is NEXUS?

Infrastructure fails in chains: a power cut stops a pump, the pump stops the water tank, the tank leaves a building dry. NEXUS lets you model that chain and ask:

- What happens if the primary electricity supply fails?
- What if water availability drops by 50%?
- Which buildings are only *indirectly* affected, and through which path?
- Which intervention reduces the modelled impact most, and by how much?
- How sensitive is the answer to a capacity or dependency I'm unsure about?

It is a **simulator, not a chatbot**. Every number comes from explicit, deterministic, tested calculations. The optional AI assistant can reword an explanation but can never supply a number.

The bundled demo, **NEXUS Campus**, is a synthetic college campus with 21 nodes and 50 connections: grid, backup generator, water, network, drainage, roads and buildings.

## Features

| | |
|---|---|
| **Model** | Build environments on an interactive graph (drag, connect, search, validate, autosave). Explore upstream and downstream dependencies and a structural ranking of important nodes. |
| **Scenarios** | Failure, capacity reduction, road closure, resource shortage, maintenance, recovery, or several at once. Drafts, final versions, new versions, duplicate, archive. |
| **Simulation** | Deterministic steady-state solver per time step, with required, partial and backup dependencies, resource quantities, cycles and recovery. Every affected node gets a direct/indirect label and a dependency trace. |
| **Improve and compare** | Plan interventions (backup supply, more capacity, less demand, new connections) as scenario versions. Compare side by side with reliability warnings and "why" explanations. It never declares a universal winner. |
| **Uncertainty** | One-at-a-time sensitivity sweeps and seeded Monte Carlo. Distributions are labelled as assumptions, not probabilities. |
| **Output** | Reports as PDF, JSON and CSV, plus explanations that cite numbered facts, with optional fact-checked AI wording. |
| **Quality** | Server-side validation, request and rate limits, safe errors, transactions, a frozen baseline snapshot per run, and a keyboard-accessible, responsive UI. |

## Screenshots

<table>
  <tr>
    <td width="50%"><img src="docs/images/dashboard.png" alt="Dashboard"><br><sub><b>Dashboard.</b> Every figure comes from stored data.</sub></td>
    <td width="50%"><img src="docs/images/editor.png" alt="Environment editor"><br><sub><b>Editor.</b> Dependency graph of NEXUS Campus.</sub></td>
  </tr>
  <tr>
    <td><img src="docs/images/compare.png" alt="Scenario comparison"><br><sub><b>Comparison.</b> Raw and adjusted scores with reliability notes.</sub></td>
    <td><img src="docs/images/sensitivity.png" alt="Sensitivity sweep"><br><sub><b>Sensitivity.</b> Generator capacity vs. impact score.</sub></td>
  </tr>
  <tr>
    <td><img src="docs/images/explain.png" alt="Explanation with cited facts"><br><sub><b>Explanations.</b> Every sentence cites a numbered fact.</sub></td>
    <td><img src="docs/images/report.png" alt="Report preview"><br><sub><b>Reports.</b> Preview, then download PDF, JSON or CSV.</sub></td>
  </tr>
</table>

<sub>Shown in the dark "Obsidian Copper" theme, defined in [`docs/theme.md`](docs/theme.md).</sub>

---

## Quick start

**Requirements:** Python 3.12+, Node.js 22.12+ (or 20.19+) with npm. Git is optional. Developed on Windows, verified on Linux. No paid service, account or API key is needed.

### 1. Start the backend

<details open>
<summary><b>macOS / Linux</b></summary>

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
alembic upgrade head          # create/update the database BEFORE starting the server
uvicorn app.main:app --reload
```
</details>

<details>
<summary><b>Windows (PowerShell)</b></summary>

```powershell
cd backend
python -m venv .venv                 # first time only
.venv\Scripts\Activate.ps1           # prompt should now start with (.venv)
pip install -r requirements.txt
alembic upgrade head                 # create/update the database BEFORE starting the server
uvicorn app.main:app --reload
```

If PowerShell refuses to run `Activate.ps1`, run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once and retry.
</details>

The API is now at **http://127.0.0.1:8000** with interactive docs at **/docs**. Leave this terminal running.

### 2. Start the frontend

In a **second** terminal:

```bash
cd frontend
npm install
npm run dev
```

Open **http://localhost:5173**. The dev server proxies `/api` to the backend.

To stop, press `Ctrl + C` in each terminal. Your data stays in `backend/nexus.db`.

---

## Your first five minutes

1. **Environments** → **Load NEXUS Campus demo**, then open it to see the graph.
2. **Scenarios** → select the campus → **Add sample scenarios** (four final scenarios, labelled as simulated demonstrations).
3. Open **Primary electricity supply failure** → **Run simulation**.

You should see:

| Metric | Expected |
|---|---|
| Affected nodes | **14 of 21** (1 direct, 13 indirect) |
| Failed / degraded | **1 / 13** |
| Impact score | **0.455** (modelled index, 0 to 1) |
| Unserved electricity | **470 kW** |

Click **Main Substation**: its service level drops from **100% to 41%**, because only the 400 kW backup generator (connection strength 0.8) still feeds it. That is 320 kW of the 790 kW it wants.

Now the interesting part. Raise the generator to **1000 kW** in a new intervention version and compare: the score falls from **0.455 to 0.065**, and the shortfall disappears at about **987.5 kW** (790 ÷ 0.8).

The full walk-through, including sensitivity and reports, is in [`docs/demo-guide.md`](docs/demo-guide.md).

---

## How it works

### The model

- An environment is a **directed graph**. An edge **A → B** means *A supplies B* (B depends on A).
- Three relationship types: **required** (a bottleneck), **partial** (losses multiply) and **backup** (adds supply). Edges between nodes of the same resource carry quantities (kW, kL/day).
- Each time step, starting at every event start or end, is solved to a **steady state**. Cycles are solved by bounded iteration and reported if they don't converge.
- The **impact score** is the importance-weighted loss of service level versus baseline, where *w* is node importance:

```text
impact = Σ w · max(0, L_baseline − L_scenario) / Σ w · L_baseline      (0 to 1)
```

- The model is **deterministic**: identical inputs and model version give identical results. Monte Carlo is the only random part, and it is seeded and reproducible.

Full rules: [`simulation-model.md`](docs/simulation-model.md), [`graph-conventions.md`](docs/graph-conventions.md), [`event-rules.md`](docs/event-rules.md).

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

1. The browser calls `POST /api/scenarios/{id}/simulate`. Only a **final** scenario version can run.
2. The server copies the environment's nodes, edges and the scenario's events into a **snapshot**, applying any interventions to a *copy*.
3. The pure engine validates and solves it. It never touches the database.
4. The snapshot, results, warnings and assumptions are saved in **one transaction**. Invalid input saves nothing, and a failed run never corrupts existing data.
5. Results, comparisons, analyses, reports and explanations are all built from these stored rows.

The baseline environment is **never modified** by a scenario, and every simulation stays linked to the exact scenario version and snapshot that produced it.

---

## Reports and explanations

**Reports.** The **Reports** page builds a preview from the stored results of one completed simulation: events, metrics, affected nodes, dependency traces, any comparison and sensitivity analysis on the same scenario version, warnings, methodology and limitations. Download as **PDF**, **JSON** or **CSV** (one row per node). Files are saved on the server exactly as downloaded.

**Built-in explanations.** On a result page, **Explain this result** answers seven questions with no AI and no key: summary, why a node was affected, main chains, a comparison, sensitive assumptions, scenarios to test next, and model limitations. Each sentence is written from a numbered fact in the stored results and shows which one.

**Optional AI wording.** Set `ANTHROPIC_API_KEY` before starting the backend:

```powershell
$env:ANTHROPIC_API_KEY = "your-key"      # PowerShell
uvicorn app.main:app --reload
```

```bash
export ANTHROPIC_API_KEY="your-key"      # macOS / Linux
uvicorn app.main:app --reload
```

The model receives *only* the numbered facts. If its answer cites no fact, or uses a number that isn't in a fact it cites, the answer is discarded and the built-in explanation is shown instead. Details: [`docs/reports-and-explanations.md`](docs/reports-and-explanations.md).

## Configuration

Everything is optional. Copy [`backend/.env.example`](backend/.env.example) to `backend/.env` (git ignores it) or set normal environment variables, which take priority over the file. The file is read only at start-up.

| Setting | Default | Purpose |
|---|---|---|
| `DATABASE_URL` | `sqlite:///./nexus.db` | Database location |
| `REPORTS_DIR` | `backend/storage/reports` | Where generated reports are stored |
| `ANTHROPIC_API_KEY` | none | Enables optional AI explanations (stays on the server) |
| `NEXUS_AI_MODEL` | `claude-sonnet-5-5` | Model for AI explanations |
| `NEXUS_ALLOWED_HOSTS` | `localhost,127.0.0.1` | Host names the server answers to |
| `NEXUS_CORS_ORIGINS` | `http://localhost:5173,http://127.0.0.1:5173` | Browser origins allowed to call the API |
| `NEXUS_MAX_BODY_BYTES` | `2000000` | Largest accepted request body |
| `NEXUS_HEAVY_LIMIT_PER_MINUTE` | `60` | Simulations, analyses, reports and explanations per client per minute |

## API

Interactive docs are at **http://127.0.0.1:8000/docs** while the backend runs. A generated reference of all 54 endpoints is in [`docs/api.md`](docs/api.md).

```powershell
Invoke-RestMethod http://127.0.0.1:8000/api/health
# status database  model_version
# ------ --------  -------------
# ok     connected 1.0.0
```

Errors are `{"detail": "..."}`:

| Code | Meaning |
|---|---|
| `404` | Not found |
| `409` | Conflict or locked (e.g. a draft scenario cannot run) |
| `413` | Request body too large |
| `422` | Invalid input |
| `429` | Too many heavy requests |
| `500` | Generic failure; details only in the server log |

## Testing and quality

```bash
# Backend and engine (venv active, from backend/)
pytest -q

# Frontend (from frontend/)
npx tsc -b          # type check
npm test            # unit and view tests
npx oxlint          # lint
npm run build       # production build
```

| Layer | Coverage |
|---|---|
| Engine | Hand-checkable small graphs for every rule: capacity reduction, propagation, direct vs. indirect, multiple events, recovery, cycles, determinism, baseline immutability, scoring |
| API | Validation, versioning, interventions, comparisons, sensitivity (including a recompute check of every stored Monte Carlo sample), reports, explanations |
| Security | Headers, host check, body and rate limits, safe errors, path traversal, CSV formula injection, key never leaking |
| End to end | One test walks the whole product on a graph with hand-worked answers |
| Browser | `tools/browser_audit.py` checks every page for WCAG 2.1 A/AA violations, sideways scrolling and JavaScript errors at 1280, 768 and 390 px |
| End to end | `pytest e2e` drives a real browser through the graph editor, scenario forms, runs, comparison, sensitivity sweep, reports and explanations (setup at the top of `e2e/conftest.py`) |

Latest results: [`docs/test-results.md`](docs/test-results.md). The browser audit needs `playwright` and `axe-core`; setup is at the top of [`tools/browser_audit.py`](tools/browser_audit.py).

<details>
<summary><b>Project structure</b></summary>

```text
nexus/
├── backend/
│   ├── app/
│   │   ├── api/         routers: environments, graph, scenarios, simulations, comparisons,
│   │   │                analyses, reports, explanations, dashboard, health
│   │   ├── engine/      pure engine: validation, events, effects, propagation, scoring, trace,
│   │   │                simulate, modifications, compare, sensitivity, narrative
│   │   ├── reports/     report building (pure), PDF/JSON/CSV rendering, safe file storage
│   │   ├── seed/        NEXUS Campus and the sample scenarios
│   │   └── config.py  database.py  models.py  schemas.py  security.py  assistant.py  envfile.py  main.py
│   ├── migrations/      Alembic migrations
│   ├── scripts/         generators for docs/api.md and docs/database.md
│   └── tests/           pytest suite
├── frontend/src/
│   └── api/  components/  pages/  graph/  results/  scenarios/  compare/  sensitivity/  reports/
├── e2e/                 Playwright click-through tests
├── tools/               browser_audit.py, seed_demo.py
└── docs/                documentation and images
```

The schema (12 tables) is in [`docs/database.md`](docs/database.md); the component diagram is in [`docs/architecture.md`](docs/architecture.md).
</details>

## Security and limitations

NEXUS has **no user accounts**. It is built for one person or a controlled network, so **do not expose it to the internet as is**. What it does provide:

- Host-name allow-list (DNS-rebinding protection), request-size limit, and a rate limit on heavy endpoints.
- Security headers on every response, restricted CORS, and generic error messages with no internals or tracebacks.
- Server-side validation of every input, database transactions, run limits and time budgets for analyses.
- Report files with random server-made names, written atomically and unreadable from outside their folder. CSV cells that look like spreadsheet formulas are neutralised.
- The AI key is read on the server only and never reaches the browser or a prompt.

Known limits (full list in [`docs/known-limitations.md`](docs/known-limitations.md)):

- Educational model: no physics, no human behaviour, no cost or feasibility.
- Analyses and reports run inside the request (20 second budget); there is no background job queue.
- SQLite only in practice; never run on PostgreSQL.
- The PDF's built-in font covers Western European text; other scripts appear as `?` (JSON and CSV keep every character).
- The graph editor and forms have no automated click-through tests.

Requirement-by-requirement status: [`docs/acceptance-checklist.md`](docs/acceptance-checklist.md).

## Troubleshooting

| Symptom | Fix |
|---|---|
| `ModuleNotFoundError` (e.g. `networkx`) | The virtual environment isn't active. Activate it; the prompt should start with `(.venv)`. |
| `Activate.ps1 cannot be loaded` | Run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once. |
| A page says a table or column is missing | Run `alembic upgrade head` in `backend`, then restart the server. |
| `Invalid host header` | Open the app as `localhost` or `127.0.0.1`, or add the name to `NEXUS_ALLOWED_HOSTS`. |
| "Backend offline" | The backend isn't running or isn't on port 8000. Start it as in step 1. |
| `429 Too many heavy requests` | Wait a minute or raise `NEXUS_HEAVY_LIMIT_PER_MINUTE`. |
| `.env` changes have no effect | Restart the backend. |
| PDF shows `?` for some letters | Built-in font limit. Use the JSON or CSV report instead. |
| `npm run dev` fails | Check `node --version` (22.12+ or 20.19+), then re-run `npm install`. |

## Documentation

| Topic | File |
|---|---|
| Guided demo with expected numbers | [`demo-guide.md`](docs/demo-guide.md) |
| Components, data flow, design rules | [`architecture.md`](docs/architecture.md) |
| ER diagram (generated) | [`database.md`](docs/database.md) |
| API reference (generated) | [`api.md`](docs/api.md) |
| Calculation rules | [`simulation-model.md`](docs/simulation-model.md), [`graph-conventions.md`](docs/graph-conventions.md), [`event-rules.md`](docs/event-rules.md) |
| Interventions and comparison | [`interventions-and-comparison.md`](docs/interventions-and-comparison.md) |
| Sweeps and Monte Carlo | [`sensitivity-analysis.md`](docs/sensitivity-analysis.md) |
| Reports and the explanation assistant | [`reports-and-explanations.md`](docs/reports-and-explanations.md) |
| Colours and fonts | [`theme.md`](docs/theme.md) |
| Last full test run | [`test-results.md`](docs/test-results.md) |
| What NEXUS does not do | [`known-limitations.md`](docs/known-limitations.md) |
| Requirements and evidence | [`acceptance-checklist.md`](docs/acceptance-checklist.md) |
| Abstract and presentation outline | [`project-abstract.md`](docs/project-abstract.md) |

## Development notes

- **Change the database:** edit `backend/app/models.py`, run `alembic revision --autogenerate -m "describe the change"`, then `alembic upgrade head`. Add new columns as nullable so existing rows survive.
- **Regenerate docs** (from `backend/`, venv active): `python scripts/export_api_docs.py` and `python scripts/export_er.py`.
- **Frontend conventions:** strict TypeScript (unused variables are build errors), `import type` for types, no enums, Tailwind v4 theme tokens in `frontend/src/index.css`.
- **Where numbers come from:** only the engine in `backend/app/engine`. Nothing in the interface, reports or explanations invents a value.

## Roadmap

Future Scopes:

- [ ] Background job queue for long analyses
- [ ] User accounts
- [ ] Geographic map view
- [ ] Time slider on the results graph
- [ ] Events that target nodes added by an intervention
- [ ] Unicode font for PDF reports
- [ ] Run against PostgreSQL

---

<div align="center">
<sub>NEXUS: The What-If Engine · An educational simulation project · Synthetic data, transparent calculations</sub>
</div>
