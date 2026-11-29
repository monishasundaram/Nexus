"""Shared builders for the Phase 8 tests: a stored-simulation payload made with the real engine on NEXUS Campus."""
from app.engine.simulate import run_simulation
from app.seed.plain import campus_graph, sample_events
from app.seed.scenarios import SAMPLE_SCENARIOS


def payload_for(index: int = 0, sim_id: int = 1, assumptions=None) -> tuple[dict, dict]:
    ids, nodes, edges = campus_graph()
    spec = SAMPLE_SCENARIOS[index]
    events = sample_events(spec, ids)
    result = run_simulation(nodes, edges, events)
    return {
        "id": sim_id, "scenario_id": sim_id, "scenario_name": spec["name"], "scenario_version": 1,
        "environment_id": 1, "environment_name": "NEXUS Campus", "model_version": result["model_version"],
        "started_at": "2026-01-01T00:00:00+00:00",
        "snapshot": {"environment": {"id": 1, "name": "NEXUS Campus", "model_version": "1.0.0", "is_demo": True},
                     "scenario": {"id": sim_id, "name": spec["name"], "version": 1, "description": "",
                                  "assumptions": assumptions or []},
                     "nodes": nodes, "edges": edges, "events": events, "base_hash": "abc123"},
        "result": result,
    }, ids
