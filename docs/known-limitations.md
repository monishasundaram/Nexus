# Known limitations

## Scientific
* The model is an **educational simplification** with synthetic data. It does not model physics (power flow, hydraulics, traffic), human behaviour, cost, repair crews or feasibility.
* The impact score is a **modelled index** from importance weights the user or the demo chose. It is not a probability and has not been calibrated against real events.
* Time is handled as a sequence of **steady states**, one per change point; transients between them are not modelled. Only the peak step is shown on the results graph (no time slider yet).
* Sweeps change one input at a time (no interactions). Monte Carlo draws inputs independently from user-chosen distributions; those are assumptions, not data. A sweep's "largest step" depends on the values the user chose.
* In capacity, demand and strength analyses the score of each run is measured against that run's own baseline.
* The explanation checker verifies numbers and citations, not wording; an AI could still phrase a true number misleadingly.

## Security and operations
* **No authentication or user accounts.** Use only on a local or controlled network. Host checking, request limits and rate limits reduce accidents; they are not a substitute for login if exposed to the internet.
* The rate limiter is in memory and per process (a restart clears it; several server processes would each count separately).
* Analyses and report generation run **inside the request** with a 20-second budget; there is no background job queue. Very large jobs are refused, not queued.
* Report files are stored on the server's disk; there is no per-user protection of downloads (see the first point).
* SQLite is the default. The suite (307 tests) and the migrations (up, down one, up) were run on **PostgreSQL 16** with the `psycopg2` driver (set `TEST_DATABASE_URL`; see `backend/requirements-postgres.txt`). The `psycopg` v3 driver crashed on the pinned SQLAlchemy 2.1.6 while reading the server version, so it is not supported yet. CI for PostgreSQL is written but has not yet run on GitHub.
* Backups and data export are manual (copy `nexus.db` and `storage/reports`).

## Features not built
* The optional **Leaflet map** view; a **time slider** for the results graph; reordering interventions; events that target nodes added by an intervention; per-user accounts.
* **PDF fonts** cover Western European text only; other scripts print as `?` in the PDF (JSON and CSV are complete).
* The frontend has unit tests for its logic and the browser audit tool, plus **13 automated click-through tests** in `e2e/` (Playwright, real backend, real frontend, Chromium). They cover the graph editor (create, add, move, connect, edit, delete), scenario forms (save, validate, finalize, run, the demo reference result), comparison, a sensitivity sweep, downloading PDF, JSON and CSV reports, and fact-based explanations. They do **not** yet cover interventions, the Monte Carlo form, import/export, the dashboard or the theme switch, and they run on SQLite and Chromium only (not PostgreSQL, Firefox, WebKit or Windows).
* Not tested: Windows with Python 3.14 (development was verified on Python 3.12), and a successful answer from a real AI provider (only the failure path and a mock were exercised).
