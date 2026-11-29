"""Assemble a report from PERSISTED results. Pure: no database, no clock except the timestamp passed in."""
from collections import Counter

from ..engine.narrative import KIND_LABEL, collect_facts, explain, fmt

REPORT_VERSION = 1

METHODOLOGY = [
    "The environment is a directed graph. An edge A -> B means A supplies B (B depends on A).",
    "Each node has an own factor from its state and active events; required connections act as a bottleneck, partial "
    "connections multiply losses, backup connections add supply, and resource nodes pass quantities.",
    "Each time step (the start and end of every event) is solved to a steady state. Cycles are solved by bounded sweeps.",
    "The impact score is the importance-weighted loss of service level compared with the baseline, between 0 and 1.",
    "The headline results are those of the peak time step.",
]


def _baseline(snap: dict) -> dict:
    nodes, edges = snap["nodes"], snap["edges"]
    return {
        "description": f"{len(nodes)} nodes and {len(edges)} connections, captured when the simulation started.",
        "nodes_by_category": dict(sorted(Counter(n["category"] for n in nodes).items())),
        "edges_by_type": dict(sorted(Counter(e["relationship_type"] for e in edges).items())),
        "non_operational_nodes": [{"name": n["name"], "state": n["state"]} for n in nodes if n["state"] != "operational"],
    }


def _provenance(env: dict, model_version: str) -> list[dict]:
    items = [
        {"kind": "User inputs", "text": "The scenario's events, assumptions and any interventions were entered by the user."},
        {"kind": "Synthetic data" if env.get("is_demo") else "Environment data",
         "text": "The environment is synthetic demonstration data (NEXUS Campus)." if env.get("is_demo")
         else "The environment was entered by the user and is not validated against real infrastructure."},
        {"kind": "Model assumptions", "text": "See the assumptions and limitations sections."},
        {"kind": "Deterministic calculation", "text": f"Every number in the results comes from the NEXUS simulation engine, model version {model_version}, with no randomness."},
        {"kind": "Estimates", "text": "The impact score is a modelled index, not a probability, and is not calibrated against real events."},
        {"kind": "AI-generated text", "text": "None. The explanation in this report is produced by deterministic rules from the stored results."},
    ]
    return items


def _sens(a: dict) -> dict:
    r = a["result"]
    base = {"id": a["id"], "kind": r["kind"], "created_at": a["created_at"], "notes": r["notes"], "warnings": r.get("warnings", [])}
    if r["kind"] == "sweep":
        base["parameters"] = [{"label": p["label"], "unit": p["unit"], "current_value": p["baseline_value"],
                               "values_tested": [pt["value"] for pt in p["points"]], **p["summary"]} for p in r["parameters"]]
        base["ranking"] = r["ranking"]
    else:
        base["seed"], base["runs"] = r["seed"], r["runs"]
        base["distributions"] = r["distributions"]
        base["impact_score_stats"] = r["stats"]["impact_score"]
        base["correlations"] = r["correlations"]
    return base


def _comparison(c: dict) -> dict:
    keep = ("impact_score", "failed_nodes", "degraded_nodes", "affected_nodes")
    return {"id": c["id"], "reference_id": c["reference_id"], "simulations": [{"id": s["id"], "label": s["label"]} for s in c["simulations"]],
            "metrics": [{"label": m["label"], "values": m["values"]} for m in c["metrics"] if m["key"] in keep or m["key"].startswith("unserved")]
                       or [{"label": m["label"], "values": m["values"]} for m in c["metrics"][:6]],
            "explanations": [{"headline": e["headline"], "details": e["details"]} for e in c["explanations"]],
            "warnings": [w["message"] if isinstance(w, dict) else str(w) for w in c["warnings"]]}


def build_report(payload: dict, analyses: list[dict], comparisons: list[dict], generated_at: str) -> dict:
    res, snap = payload["result"], payload["snapshot"]
    m = res["metrics"]
    env = snap["environment"]
    book = collect_facts(payload, analyses, comparisons)
    summary = explain("summary", book, payload, analyses)
    return {
        "report_version": REPORT_VERSION,
        "generated_at": generated_at,
        "title": f"NEXUS simulation report: {payload['scenario_name']} v{payload['scenario_version']} (simulation #{payload['id']})",
        "disclaimer": "Educational what-if simulation using synthetic or user-provided data. Not a validated forecast, "
                      "not an engineering assessment, and not a prediction of real events.",
        "provenance": _provenance(env, payload["model_version"]),
        "identifiers": {
            "simulation_id": payload["id"], "scenario_id": payload["scenario_id"], "scenario_name": payload["scenario_name"],
            "scenario_version": payload["scenario_version"], "scenario_description": snap["scenario"].get("description", ""),
            "environment_id": payload["environment_id"], "environment_name": payload["environment_name"],
            "is_demo_environment": bool(env.get("is_demo")), "model_version": payload["model_version"],
            "simulation_started_at": payload["started_at"], "evaluated_at": res["evaluated_at"], "base_hash": snap.get("base_hash"),
        },
        "baseline": _baseline(snap),
        "events": [{"label": e["label"], "type": e["type"], "start_time": e["start_time"], "duration": e["duration"], "params": e["params"]}
                   for e in res["events"]],
        "modifications": list(snap.get("modification_labels", [])),
        "scenario_assumptions": list(snap["scenario"].get("assumptions", [])),
        "summary": {**{k: m[k] for k in ("impact_score", "peak_time", "final_time", "final_score", "recovered_at", "impact_hours")},
                    "total_nodes": m["total_nodes"], "affected_nodes": m["affected_nodes"], "direct_nodes": m["direct_nodes"],
                    "indirect_nodes": m["indirect_nodes"], "failed_nodes": m["failed_nodes"], "degraded_nodes": m["degraded_nodes"],
                    "improved_nodes": m["improved_nodes"], "affected_categories": m["affected_categories"],
                    "score_by_category": m["score_by_category"]},
        "unserved": res["unserved"],
        "node_results": res["node_results"],
        "affected_nodes": [n for n in res["node_results"] if n["impact"] != "none" or n["trend"] != "same"],
        "traces": res["traces"],
        "capacity": res["capacity"],
        "timeline": res["timeline"],
        "explanation": {"kind": "summary", "title": KIND_LABEL["summary"], "mode": "deterministic",
                        "paragraphs": summary["paragraphs"], "facts": book.facts},
        "comparisons": [_comparison(c) for c in comparisons],
        "sensitivity": [_sens(a) for a in analyses],
        "warnings": res["warnings"],
        "assumptions": res["assumptions"],
        "limitations": res["limitations"],
        "formula": res["formula"],
        "methodology": METHODOLOGY,
    }
