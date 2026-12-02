# Database (ER diagram)

Generated from the SQLAlchemy models by `backend/scripts/export_er.py`. `||--o{` means one parent row has many child rows. Every foreign key cascades or sets null as shown, and SQLite foreign-key enforcement is switched on at connection time.

```mermaid
erDiagram
  ai_explanations {
    INTEGER id PK
    INTEGER simulation_id FK
    TEXT question
    TEXT answer
    JSON source_refs
    DATETIME created_at
  }
  analyses {
    INTEGER id PK
    INTEGER scenario_id FK
    INTEGER scenario_version
    VARCHAR(20) kind
    VARCHAR(20) status
    JSON config
    JSON snapshot
    JSON result
    VARCHAR(20) model_version
    VARCHAR(500) error_summary
    DATETIME created_at
    DATETIME completed_at
  }
  comparisons {
    INTEGER id PK
    JSON simulation_ids
    DATETIME created_at
  }
  edges {
    INTEGER id PK
    INTEGER environment_id FK
    INTEGER source_id FK
    INTEGER destination_id FK
    VARCHAR(30) relationship_type
    FLOAT strength
    FLOAT capacity
    TEXT description
    JSON meta
    DATETIME created_at
    DATETIME updated_at
  }
  environments {
    INTEGER id PK
    INTEGER project_id FK
    VARCHAR(120) name
    TEXT description
    VARCHAR(20) model_version
    BOOLEAN is_demo
    DATETIME created_at
    DATETIME updated_at
  }
  nodes {
    INTEGER id PK
    INTEGER environment_id FK
    VARCHAR(120) name
    VARCHAR(30) category
    TEXT description
    FLOAT pos_x
    FLOAT pos_y
    VARCHAR(20) state
    FLOAT capacity
    FLOAT demand
    FLOAT importance
    FLOAT latitude
    FLOAT longitude
    JSON meta
    DATETIME created_at
    DATETIME updated_at
  }
  projects {
    INTEGER id PK
    VARCHAR(120) name
    TEXT description
    DATETIME created_at
    DATETIME updated_at
  }
  reports {
    INTEGER id PK
    INTEGER simulation_id FK
    VARCHAR(10) format
    VARCHAR(300) storage_ref
    DATETIME created_at
  }
  scenario_events {
    INTEGER id PK
    INTEGER scenario_id FK
    VARCHAR(30) event_type
    INTEGER target_node_id FK
    JSON params
    FLOAT start_time
    FLOAT duration
  }
  scenarios {
    INTEGER id PK
    INTEGER environment_id FK
    INTEGER parent_id FK
    VARCHAR(120) name
    INTEGER version
    TEXT description
    VARCHAR(20) status
    BOOLEAN is_archived
    JSON assumptions
    JSON modifications
    DATETIME created_at
    DATETIME updated_at
  }
  simulation_results {
    INTEGER id PK
    INTEGER simulation_id FK
    JSON node_results
    JSON aggregate_metrics
    JSON dependency_traces
    JSON warnings
    JSON assumptions
  }
  simulations {
    INTEGER id PK
    INTEGER scenario_id FK
    INTEGER scenario_version
    JSON baseline_snapshot
    VARCHAR(20) model_version
    VARCHAR(20) status
    DATETIME started_at
    DATETIME completed_at
    TEXT error_summary
  }
  environments ||--o{ edges : "environment_id (CASCADE)"
  environments ||--o{ nodes : "environment_id (CASCADE)"
  environments ||--o{ scenarios : "environment_id (CASCADE)"
  nodes ||--o{ edges : "destination_id (CASCADE)"
  nodes ||--o{ edges : "source_id (CASCADE)"
  nodes ||--o{ scenario_events : "target_node_id (SET NULL)"
  projects ||--o{ environments : "project_id (CASCADE)"
  scenarios ||--o{ analyses : "scenario_id (CASCADE)"
  scenarios ||--o{ scenario_events : "scenario_id (CASCADE)"
  scenarios ||--o{ scenarios : "parent_id (SET NULL)"
  scenarios ||--o{ simulations : "scenario_id (CASCADE)"
  simulations ||--o{ ai_explanations : "simulation_id (CASCADE)"
  simulations ||--o{ reports : "simulation_id (CASCADE)"
  simulations ||--o{ simulation_results : "simulation_id (CASCADE)"
```

Tables: `ai_explanations`, `analyses`, `comparisons`, `edges`, `environments`, `nodes`, `projects`, `reports`, `scenario_events`, `scenarios`, `simulation_results`, `simulations`.

Schema changes are made only through Alembic migrations (`backend/migrations/versions`).