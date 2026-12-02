# NEXUS: The What-If Engine

*Change One Thing. Discover Everything That Follows.*

NEXUS is an educational what-if simulation platform. You build a directed dependency graph of infrastructure (the demo is a
synthetic college campus: power, water, drainage, roads, communications, buildings), apply hypothetical disruptions, and see
the modelled consequences. Every number comes from an explicit, deterministic, tested calculation. An optional AI assistant can
reword explanations but can never supply a number.

> **Honesty note.** NEXUS is a teaching and exploration tool using synthetic or user-entered data. It is not a validated
> forecaster, not an engineering digital twin, and the impact score is a modelled index, not a probability.

## What it does

| Area | Features |
|---|---|
| Model | Environment builder (React Flow), validation, dependency explorer (upstream/downstream, structural ranking) |
| Scenarios | Events: failure, capacity reduction, road closure, resource shortage, maintenance, recovery; drafts, final versions, new versions, duplicate, archive |
| Engine | Deterministic steady-state solver per time step, cycle handling, importance-weighted impact score, dependency traces |
| Compare and improve | Intervention planner (backup supply, capacity, demand, edges), side-by-side comparison with reliability warnings |
| Analysis | One-at-a-time sensitivity sweeps; seeded Monte Carlo with explicit user-chosen distributions |
| Output | Reports (PDF, JSON, CSV), built-in and optional AI explanations with cited facts |

## Requirements

* Windows, macOS or Linux; **Python 3.12 or newer**; **Node.js 22.12 or newer, or 20.19+** (with npm; the Vite 8 requirement). Git is optional.
* Tested here on Python 3.12 and Node 22 on Linux. Your Windows + Python 3.14 combination is not covered by my test runs.

## Run it (Windows PowerShell)

```powershell
# 1. Backend (first terminal)
cd C:\dev\nexus\backend
python -m venv .venv                       # first time only
.venv\Scripts\Activate.ps1
pip install -r requirements.txt            # first time, and after updates
alembic upgrade head                       # creates/updates the database; run it BEFORE starting the server
uvicorn app.main:app --reload              # http://127.0.0.1:8000  (interactive API docs at /docs)

# 2. Frontend (second terminal)
cd C:\dev\nexus\frontend
npm install                                # first time, and after updates
npm run dev                                # http://localhost:5173
```

Open http://localhost:5173, go to **Environments** and press **Load NEXUS Campus demo**, then open **Scenarios**, select the campus and press **Add sample scenarios**.
`docs/demo-guide.md` walks through a full demonstration with the numbers you should see.

If PowerShell refuses to run `Activate.ps1`, run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once.

## Settings

All settings are optional. Copy `backend/.env.example` to `backend/.env` and edit it (the file is ignored by git), or set normal
environment variables. The most useful:

| Setting | Default | Purpose |
|---|---|---|
| `ANTHROPIC_API_KEY` | none | Turns on the optional AI explanations. Stays on the server. |
| `NEXUS_ALLOWED_HOSTS` | `localhost,127.0.0.1` | Host names the server answers to |
| `NEXUS_HEAVY_LIMIT_PER_MINUTE` | `60` | Simulations/analyses/reports per client per minute |
| `DATABASE_URL` | `sqlite:///./nexus.db` | Database location |

## Tests

```powershell
cd backend ; .venv\Scripts\Activate.ps1 ; pytest -q          # backend and engine
cd frontend ; npx tsc -b ; npm test ; npx oxlint ; npm run build
```

`docs/test-results.md` records the last full run. `tools/browser_audit.py` re-checks accessibility, responsiveness and
JavaScript errors on every page in a real browser (setup steps are at the top of that file).

## Security in one paragraph

There are **no user accounts**. NEXUS is meant for one person or a controlled network. The server only answers to allowed Host
names, limits request size and the rate of heavy requests, sends security headers, validates every input on the server, never
shows internal errors to the browser, and keeps the AI key on the server. Do not expose it to the internet as it is. Details
and the full list of limitations are in `docs/known-limitations.md`.

## Documentation

| File | Contents |
|---|---|
| `docs/architecture.md` | Components, data flow, folder layout |
| `docs/database.md` | ER diagram (generated from the models) |
| `docs/api.md` | API reference (generated from the application) |
| `docs/simulation-model.md`, `docs/graph-conventions.md`, `docs/event-rules.md` | The calculation rules |
| `docs/interventions-and-comparison.md`, `docs/sensitivity-analysis.md`, `docs/reports-and-explanations.md` | Later modules |
| `docs/demo-guide.md` | Step-by-step demonstration with expected numbers |
| `docs/test-results.md` | Actual results of the last full test run |
| `docs/known-limitations.md` | What NEXUS does not do |
| `docs/acceptance-checklist.md` | Every requirement with its status and evidence |
| `docs/project-abstract.md` | Abstract and presentation outline |

## Common problems

* **`ModuleNotFoundError` (for example `networkx`)**: the virtual environment is not active; the prompt should start with `(.venv)`.
* **A page says the database has no table**: run `alembic upgrade head` in `backend`, then restart the server.
* **`Invalid host header`**: you opened the backend by a name that is not in `NEXUS_ALLOWED_HOSTS`.
* **PDF shows `?` instead of Tamil or other non-Western letters**: the built-in PDF font is Western European only; JSON and CSV keep every character.
* **`429 Too many heavy requests`**: wait a minute or raise `NEXUS_HEAVY_LIMIT_PER_MINUTE`.
