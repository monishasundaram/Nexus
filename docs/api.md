# NEXUS API reference

54 endpoints.

Generated from the running application by `backend/scripts/export_api_docs.py`. The live, interactive version is at http://127.0.0.1:8000/docs while the backend is running.

## Conventions

* Every route is under `/api`. Bodies and responses are JSON (reports are files).
* Errors are `{"detail": "..."}`: `404` not found, `409` conflict or locked (for example a draft scenario cannot run), `413` body too large, `422` invalid input, `429` too many heavy requests (see `Retry-After`), `500` generic failure (details only in the server log).
* There is no login. The server only accepts the Host names in `NEXUS_ALLOWED_HOSTS` (default localhost and 127.0.0.1).
* Rate-limited routes (60 per minute per client by default): simulate, sensitivity, monte-carlo, reports, explain, comparisons.

## Health

| Method | Path | Summary | Body | Success | Query |
|---|---|---|---|---|---|
| GET | `/api/health` | Health | - | 200 | - |

## Dashboard

| Method | Path | Summary | Body | Success | Query |
|---|---|---|---|---|---|
| GET | `/api/dashboard` | Dashboard | - | 200 | - |

## Environments

| Method | Path | Summary | Body | Success | Query |
|---|---|---|---|---|---|
| POST | `/api/demo/campus` | Load Demo Campus | - | 201 | - |
| GET | `/api/environments` | List Environments | - | 200 | - |
| POST | `/api/environments` | Create Environment | EnvironmentCreate | 201 | - |
| DELETE | `/api/environments/{env_id}` | Delete Environment | - | 204 | - |
| GET | `/api/environments/{env_id}` | Get Environment | - | 200 | - |
| PATCH | `/api/environments/{env_id}` | Update Environment | EnvironmentUpdate | 200 | - |
| POST | `/api/environments/{env_id}/duplicate` | Duplicate Environment | - | 201 | - |
| POST | `/api/environments/{env_id}/validate` | Validate Environment | - | 200 | - |

## Nodes, connections and event types

| Method | Path | Summary | Body | Success | Query |
|---|---|---|---|---|---|
| DELETE | `/api/edges/{edge_id}` | Delete Edge | - | 204 | - |
| PATCH | `/api/edges/{edge_id}` | Update Edge | EdgeUpdate | 200 | - |
| POST | `/api/environments/{env_id}/edges` | Create Edge | EdgeCreate | 201 | - |
| POST | `/api/environments/{env_id}/nodes` | Create Node | NodeCreate | 201 | - |
| DELETE | `/api/nodes/{node_id}` | Delete Node | - | 204 | - |
| PATCH | `/api/nodes/{node_id}` | Update Node | NodeUpdate | 200 | - |

## Scenarios and interventions

| Method | Path | Summary | Body | Success | Query |
|---|---|---|---|---|---|
| POST | `/api/environments/{env_id}/demo-scenarios` | Add Sample Scenarios | - | 201 | - |
| POST | `/api/environments/{env_id}/scenarios` | Create Scenario | ScenarioIn | 201 | - |
| GET | `/api/event-types` | List Event Types | - | 200 | - |
| GET | `/api/scenarios` | List Scenarios | - | 200 | environment_id, event_type, q, archived, sort |
| DELETE | `/api/scenarios/{sid}` | Delete Scenario | - | 204 | force |
| GET | `/api/scenarios/{sid}` | Get Scenario | - | 200 | - |
| PUT | `/api/scenarios/{sid}` | Update Scenario | ScenarioIn | 200 | - |
| POST | `/api/scenarios/{sid}/archive` | Archive Scenario | - | 200 | - |
| POST | `/api/scenarios/{sid}/duplicate` | Duplicate Scenario | - | 201 | - |
| POST | `/api/scenarios/{sid}/finalize` | Finalize Scenario | - | 200 | - |
| PUT | `/api/scenarios/{sid}/modifications` | Set Modifications | ModificationsIn | 200 | - |
| POST | `/api/scenarios/{sid}/new-version` | New Version | - | 201 | - |
| POST | `/api/scenarios/{sid}/unarchive` | Unarchive Scenario | - | 200 | - |
| POST | `/api/scenarios/{sid}/validate` | Validate Saved Scenario | - | 200 | - |

## Simulations

| Method | Path | Summary | Body | Success | Query |
|---|---|---|---|---|---|
| POST | `/api/scenarios/{sid}/simulate` | Run Scenario | - | 201 | - |
| GET | `/api/simulations` | List Simulations | - | 200 | scenario_id, limit |
| DELETE | `/api/simulations/{sim_id}` | Delete Simulation | - | 204 | - |
| GET | `/api/simulations/{sim_id}` | Get Simulation | - | 200 | - |
| GET | `/api/simulations/{sim_id}/snapshot` | Get Snapshot | - | 200 | - |

## Comparisons

| Method | Path | Summary | Body | Success | Query |
|---|---|---|---|---|---|
| GET | `/api/comparisons` | List Comparisons | - | 200 | - |
| POST | `/api/comparisons` | Create Comparison | ComparisonIn | 201 | - |
| DELETE | `/api/comparisons/{cid}` | Delete Comparison | - | 204 | - |
| GET | `/api/comparisons/{cid}` | Get Comparison | - | 200 | - |

## Sensitivity and uncertainty analyses

| Method | Path | Summary | Body | Success | Query |
|---|---|---|---|---|---|
| GET | `/api/analyses` | List Analyses | - | 200 | scenario_id, limit |
| DELETE | `/api/analyses/{aid}` | Delete Analysis | - | 204 | - |
| GET | `/api/analyses/{aid}` | Get Analysis | - | 200 | - |
| POST | `/api/scenarios/{sid}/monte-carlo` | Run Uncertainty | MonteCarloIn | 201 | - |
| GET | `/api/scenarios/{sid}/parameters` | Get Parameters | - | 200 | - |
| POST | `/api/scenarios/{sid}/sensitivity` | Run Sensitivity | SweepIn | 201 | - |

## Reports

| Method | Path | Summary | Body | Success | Query |
|---|---|---|---|---|---|
| DELETE | `/api/reports/{rid}` | Delete Report | - | 204 | - |
| GET | `/api/reports/{rid}/download` | Download Report | - | 200 | - |
| GET | `/api/simulations/{sim_id}/report` | Preview Report | - | 200 | - |
| GET | `/api/simulations/{sim_id}/reports` | List Reports | - | 200 | - |
| POST | `/api/simulations/{sim_id}/reports` | Create Report | ReportIn | 201 | - |

## Explanations

| Method | Path | Summary | Body | Success | Query |
|---|---|---|---|---|---|
| GET | `/api/explain/status` | Explain Status | - | 200 | - |
| DELETE | `/api/explanations/{eid}` | Delete Explanation | - | 204 | - |
| POST | `/api/simulations/{sim_id}/explain` | Explain Simulation | ExplainIn | 201 | - |
| GET | `/api/simulations/{sim_id}/explanations` | List Explanations | - | 200 | - |
