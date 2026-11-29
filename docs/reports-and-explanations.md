# Reports and explanations (Phase 8)

## Reports
A report describes ONE completed simulation and is built only from persisted data (`simulation_results`, the stored
snapshot, and, where they exist, saved comparisons and completed analyses of the same scenario version).

Sections: identifiers, where the numbers come from (user inputs / synthetic data / model assumptions / deterministic
calculation / estimates / AI-generated text), baseline description, events, interventions, summary metrics, deterministic
explanation, affected nodes, dependency traces, capacity and timeline, comparisons, sensitivity and uncertainty analyses,
warnings, methodology, assumptions, limitations and the score formula.

| Format | Content |
|---|---|
| PDF | Readable report of all sections (first 40 traces and 60 timeline rows; the rest are in the JSON) |
| JSON | The complete report document, UTF-8 |
| CSV | One row per node (levels, states, impact class), UTF-8 with a byte-order mark for Excel; cells that start like a spreadsheet formula are prefixed with an apostrophe |

* `GET /api/simulations/{id}/report` previews the report without storing anything.
* `POST /api/simulations/{id}/reports {format}` generates and stores the file; `GET /api/reports/{id}/download` returns it as an
  attachment (`nosniff`, `no-store`); `DELETE /api/reports/{id}` removes the row and the file.
* Files live in `backend/storage/reports` (override with the `REPORTS_DIR` environment variable) under random names made by
  the server. A stored reference that points outside that folder is refused. Files are written atomically; if the database
  row cannot be saved the file is removed. Deleting a simulation removes its report files; files left by other cascading
  deletes are tidied the next time a report is generated.
* A stored report is a snapshot of the moment it was generated; later edits never change it.
* Only completed simulations can be reported on (409 otherwise). There is no login yet (Phase 9): the downloads are
  protected only by being on a local server.
* The PDF uses a built-in font covering Western European text; other scripts (for example Tamil) show as "?" in the PDF.
  JSON and CSV keep every character.

## Explanations
Every explanation starts from numbered FACTS (`F1`, `F2`, ...) written from the stored result: scenario and events, headline
metrics, unserved quantities, the most affected nodes, per-node levels and dependency paths, longest chains, assumptions,
limitations, the formula, warnings, sensitivity analyses and comparisons. A fact is plain text with the numbers formatted
once (`engine/narrative.py`).

Built-in questions (no AI, no key, no randomness): summary, why a node was affected, main dependency chains, comparison,
sensitive assumptions (from stored analyses; says so when there is none), scenarios to test next (rule-based ideas, labelled
as not predictions), and model limitations. The answer is the facts' own sentences, each with its citation.

Optional AI (`assistant.py`): set `ANTHROPIC_API_KEY` in the environment of the server (never in the browser), optionally
`NEXUS_AI_MODEL`. The model receives only the numbered facts and the question, and must answer in plain prose citing facts.
The answer is then CHECKED: it must cite existing facts, and every number in it must appear in a fact it cites. An answer
that fails the check, or any provider error, is discarded and the built-in answer is shown with a note saying why. Free-text
questions need the AI; without a key they are refused. The check cannot judge wording, so a model can still phrase a true
number misleadingly; the facts shown beside every answer are the source of truth.

Each answer is stored in `ai_explanations` (`question`, `answer`, `source_refs` = metadata item followed by the facts used).
