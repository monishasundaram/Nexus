"""Sensitivity (deterministic sweeps) and uncertainty (seeded Monte Carlo) analysis. Pure Python.

Every number comes from a real run of the simulation engine. Nothing is interpolated or estimated.
"""
import copy
import math
import random
import time

from ..config import MAX_ANALYSIS_SECONDS, MAX_MC_RUNS, MAX_SWEEP_RUNS, MAX_TIME
from .events import EVENT_TYPES
from .modifications import _has_demand
from .propagation import SimulationLimitError
from .rules import EPS, rnd
from .simulate import SimulationInputError, run_simulation
from .trace import event_label

MAX_PARAMETERS = 5
MAX_VALUES = 25
MIN_MC_RUNS = 10
MAX_SAMPLES_STORED = MAX_MC_RUNS

KINDS = {
    "capacity": {"label": "Node capacity", "target": "node", "hint": "Absolute capacity, in the node's own unit."},
    "demand_pct": {"label": "Node demand (% of nominal)", "target": "node", "hint": "100 = the declared demand."},
    "strength": {"label": "Dependency strength", "target": "edge", "hint": "A number from 0 to 1."},
    "event_duration": {"label": "Event duration (hours)", "target": "event", "hint": "How long the disruption lasts."},
    "event_pct": {"label": "Event percentage", "target": "event",
                  "hint": "The reduction or shortage percentage, above 0 and at most 100."},
}

SWEEP_NOTES = [
    "Each tested value changes ONE input. Every other input stays at its current value.",
    "Each value is a complete run of the deterministic simulation; nothing is interpolated between tested values.",
    "Results describe the model's response inside the tested ranges only. The ranking compares ranges you chose, "
    "so it is not a ranking of real-world importance.",
    "The impact score of each run is measured against the baseline of that same run. Changing a capacity, demand or "
    "dependency strength also changes that baseline (a capacity below the baseline demand creates a baseline shortfall, "
    "and only the additional loss is scored). Event percentages and durations do not change the baseline.",
]
MC_NOTES = [
    "The distributions are assumptions entered by the user. They are not measured or empirically established probabilities.",
    "Every run draws one value per parameter, independently, and applies them all together.",
    "'Share of runs' means the fraction of sampled runs. It is not a real-world probability.",
    "With the same seed, run count, distributions and scenario version, the results are identical.",
    "The impact score of each run is measured against the baseline of that same run, so sampled capacities, demands "
    "and strengths also move the baseline. Event percentages and durations do not.",
]


class AnalysisInputError(ValueError):
    def __init__(self, messages: list[str]):
        super().__init__("; ".join(messages))
        self.messages = messages


class AnalysisLimitError(RuntimeError):
    """Raised when an analysis would exceed its run or time budget."""


# ---------- parameters ----------
def _is_number(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def check_value(kind: str, v) -> str | None:
    if not _is_number(v):
        return "values must be finite numbers"
    if kind == "capacity" and not 0 <= v <= 1e9:
        return f"capacity {v:g} is outside 0 to 1,000,000,000"
    if kind == "demand_pct" and not 0 <= v <= 1000:
        return f"demand {v:g}% is outside 0 to 1000"
    if kind == "strength" and not 0 <= v <= 1:
        return f"strength {v:g} is outside 0 to 1"
    if kind == "event_duration" and not 0 < v <= MAX_TIME:
        return f"duration {v:g} h must be above 0 and at most {MAX_TIME:g}"
    if kind == "event_pct" and not 0 < v <= 100:
        return f"percentage {v:g} must be above 0 and at most 100"
    return None


def describe_parameter(kind: str, target_id: int, nodes: list[dict], edges: list[dict], events: list[dict]) -> dict:
    """Label, unit and current value of a parameter. Raises AnalysisInputError if the target is not usable."""
    if kind not in KINDS:
        raise AnalysisInputError([f"Unknown parameter kind '{kind}'."])
    names = {n["id"]: n["name"] for n in nodes}
    if kind in ("capacity", "demand_pct"):
        node = next((n for n in nodes if n["id"] == target_id), None)
        if node is None:
            raise AnalysisInputError([f"{KINDS[kind]['label']}: node {target_id} does not exist."])
        if kind == "capacity":
            unit = str((node.get("meta") or {}).get("unit", ""))
            return {"label": f"Capacity of '{node['name']}'", "unit": unit, "baseline": node["capacity"]}
        if not _has_demand(node):
            raise AnalysisInputError([f"'{node['name']}' declares no demand, so its demand cannot be varied."])
        return {"label": f"Demand of '{node['name']}' (% of nominal)", "unit": "%", "baseline": 100.0}
    if kind == "strength":
        edge = next((e for e in edges if e["id"] == target_id), None)
        if edge is None:
            raise AnalysisInputError([f"Dependency strength: connection {target_id} does not exist."])
        return {"label": f"Strength of '{names.get(edge['source_id'], '?')}' -> '{names.get(edge['destination_id'], '?')}' "
                         f"({edge['relationship_type']})", "unit": "", "baseline": edge["strength"]}
    event = next((e for e in events if e["id"] == target_id), None)
    if event is None:
        raise AnalysisInputError([f"{KINDS[kind]['label']}: event {target_id} does not exist."])
    label = event_label(event, names)
    if kind == "event_duration":
        if event["event_type"] == "recovery":
            raise AnalysisInputError([f"A recovery event has no duration: {label}."])
        return {"label": f"Duration of {label}", "unit": "h", "baseline": event["duration"]}
    spec = EVENT_TYPES[event["event_type"]]
    if not spec["param"]:
        raise AnalysisInputError([f"This event has no percentage to vary: {label}."])
    return {"label": f"{spec['param_label']} of {label}", "unit": "%", "baseline": event["params"][spec["param"]]}


def list_parameters(nodes: list[dict], edges: list[dict], events: list[dict]) -> dict:
    """Everything that can be varied, with current values. Used by the parameter picker."""
    names = {n["id"]: n["name"] for n in nodes}
    out_nodes = []
    for n in sorted(nodes, key=lambda n: n["id"]):
        out_nodes.append({"id": n["id"], "name": n["name"], "category": n["category"],
                          "capacity": n["capacity"], "unit": str((n.get("meta") or {}).get("unit", "")),
                          "has_demand": _has_demand(n)})
    out_edges = [{"id": e["id"], "label": f"{names.get(e['source_id'], '?')} -> {names.get(e['destination_id'], '?')}",
                  "relationship_type": e["relationship_type"], "strength": e["strength"]}
                 for e in sorted(edges, key=lambda e: e["id"])]
    out_events = []
    for e in sorted(events, key=lambda e: e["id"]):
        spec = EVENT_TYPES[e["event_type"]]
        out_events.append({"id": e["id"], "label": event_label(e, names), "event_type": e["event_type"],
                           "duration": e["duration"], "can_vary_duration": e["event_type"] != "recovery",
                           "pct": e["params"].get(spec["param"]) if spec["param"] else None,
                           "can_vary_pct": bool(spec["param"])})
    return {"nodes": out_nodes, "edges": out_edges, "events": out_events,
            "kinds": [{"kind": k, **v} for k, v in KINDS.items()]}


def apply_parameter(nodes: list[dict], edges: list[dict], events: list[dict], kind: str, target_id: int, value: float):
    """Returns modified COPIES (only the changed item is copied). The inputs are never touched."""
    n, e, ev = list(nodes), list(edges), list(events)
    if kind == "capacity":
        i = next(i for i, x in enumerate(n) if x["id"] == target_id)
        n[i] = {**n[i], "capacity": float(value)}
    elif kind == "demand_pct":
        i = next(i for i, x in enumerate(n) if x["id"] == target_id)
        node, factor = copy.deepcopy(n[i]), value / 100.0
        declared = (node.get("meta") or {}).get("demands")
        if isinstance(declared, dict):
            node["meta"]["demands"] = {k: v * factor if _is_number(v) else v for k, v in declared.items()}
        else:
            node["demand"] = node["demand"] * factor
        n[i] = node
    elif kind == "strength":
        i = next(i for i, x in enumerate(e) if x["id"] == target_id)
        e[i] = {**e[i], "strength": float(value)}
    elif kind == "event_duration":
        i = next(i for i, x in enumerate(ev) if x["id"] == target_id)
        ev[i] = {**ev[i], "duration": float(value)}
    elif kind == "event_pct":
        i = next(i for i, x in enumerate(ev) if x["id"] == target_id)
        ev[i] = {**ev[i], "params": {EVENT_TYPES[ev[i]["event_type"]]["param"]: float(value)}}
    return n, e, ev


def extract(result: dict) -> tuple[dict, dict]:
    """(headline metrics, node levels) of one engine run."""
    m = result["metrics"]
    metrics = {k: m[k] for k in ("impact_score", "affected_nodes", "failed_nodes", "degraded_nodes",
                                 "impact_hours", "recovered_at", "peak_time")}
    metrics["unserved"] = {k: v["scenario"] for k, v in result["unserved"].items()}
    metrics["baseline_unserved"] = {k: v["baseline"] for k, v in result["unserved"].items()}
    return metrics, {str(r["node_id"]): r["level"] for r in result["node_results"]}


def _run(nodes, edges, events, what: str) -> dict:
    try:
        return run_simulation(nodes, edges, events)
    except SimulationInputError as exc:
        raise AnalysisInputError([f"{what}: {exc}"])
    except SimulationLimitError as exc:
        raise AnalysisLimitError(f"{what}: {exc}")


def _check_time(start: float, max_seconds: float, clock) -> None:
    if clock() - start > max_seconds:
        raise AnalysisLimitError(f"The analysis exceeded its {max_seconds:g} second budget. Use fewer values or runs.")


def _baseline_warnings(result: dict) -> list[dict]:
    """Engine warnings of the unchanged scenario that the reader should know about."""
    return [w for w in result["warnings"] if w["level"] == "warning"]


def _convergence_warning(not_converged: int, total: int) -> list[dict]:
    if not not_converged:
        return []
    return [{"source": "analysis", "level": "warning", "code": "not_converged",
             "message": f"The solver did not converge in {not_converged} of {total} runs; "
                        "those runs report the last iterate."}]


# ---------- deterministic sweep ----------
def monotone(scores: list[float]) -> str:
    if all(abs(b - a) <= EPS for a, b in zip(scores, scores[1:])):
        return "flat"
    if all(b >= a - EPS for a, b in zip(scores, scores[1:])):
        return "increasing"
    if all(b <= a + EPS for a, b in zip(scores, scores[1:])):
        return "decreasing"
    return "non-monotone"


def run_sweep(nodes, edges, events, params: list[dict], *, max_seconds: float = MAX_ANALYSIS_SECONDS,
              clock=time.monotonic) -> dict:
    """params: [{kind, target_id, values}]. One-at-a-time sweep; every value is a full engine run.

    Duplicate values are removed (the result lists exactly the values that were run).
    """
    if not 1 <= len(params) <= MAX_PARAMETERS:
        raise AnalysisInputError([f"Choose between 1 and {MAX_PARAMETERS} parameters."])
    plan, errors = [], []
    seen: set[tuple] = set()
    for p in params:
        key = (p["kind"], p["target_id"])
        if key in seen:
            errors.append("The same parameter is listed twice.")
            continue
        seen.add(key)
        try:
            info = describe_parameter(p["kind"], p["target_id"], nodes, edges, events)
        except AnalysisInputError as exc:
            errors += exc.messages
            continue
        raw = list(p["values"])
        if not all(_is_number(v) for v in raw):
            errors.append(f"{info['label']}: values must be finite numbers.")
            continue
        values = sorted({float(v) for v in raw})
        if len(values) < 2:
            errors.append(f"{info['label']}: give at least 2 different values.")
        if len(values) > MAX_VALUES:
            errors.append(f"{info['label']}: at most {MAX_VALUES} values per parameter.")
        bad = [m for m in (check_value(p["kind"], v) for v in values) if m]
        if bad:
            errors.append(f"{info['label']}: {bad[0]}.")
        plan.append((p, info, values))
    total = 1 + sum(len(v) for _, _, v in plan)
    if total > MAX_SWEEP_RUNS and not errors:
        errors.append(f"This sweep needs {total} runs; the limit is {MAX_SWEEP_RUNS}.")
    if errors:
        raise AnalysisInputError(errors)

    start = clock()
    base_result = _run(nodes, edges, events, "Baseline")
    base_metrics, base_levels = extract(base_result)
    not_converged = 0 if base_result["solver"]["converged"] else 1
    out_params, ranking = [], []
    for p, info, values in plan:
        points = []
        for v in values:
            _check_time(start, max_seconds, clock)
            n, e, ev = apply_parameter(nodes, edges, events, p["kind"], p["target_id"], v)
            res = _run(n, e, ev, f"{info['label']} = {v:g}")
            not_converged += not res["solver"]["converged"]
            m, lv = extract(res)
            points.append({"value": v, "metrics": m, "node_levels": lv})
        scores = [pt["metrics"]["impact_score"] for pt in points]
        affected = [pt["metrics"]["affected_nodes"] for pt in points]
        step = max(range(len(points) - 1), key=lambda i: abs(scores[i + 1] - scores[i]))
        jump = abs(scores[step + 1] - scores[step])
        summary = {
            "score_min": rnd(min(scores)), "score_max": rnd(max(scores)), "score_range": rnd(max(scores) - min(scores)),
            "affected_range": max(affected) - min(affected), "trend": monotone(scores),
            "largest_step": {"between": [points[step]["value"], points[step + 1]["value"]],
                             "score_change": rnd(scores[step + 1] - scores[step])} if jump > EPS else None,
        }
        out_params.append({"kind": p["kind"], "target_id": p["target_id"], "label": info["label"], "unit": info["unit"],
                           "baseline_value": info["baseline"], "points": points, "summary": summary})
        ranking.append({"label": info["label"], "kind": p["kind"], "target_id": p["target_id"],
                        **{k: summary[k] for k in ("score_range", "affected_range", "trend")}})
    ranking.sort(key=lambda r: (-r["score_range"], -r["affected_range"], r["label"]))
    return {"kind": "sweep", "runs": total, "baseline": {"metrics": base_metrics, "node_levels": base_levels},
            "parameters": out_params, "ranking": ranking, "notes": list(SWEEP_NOTES),
            "warnings": _baseline_warnings(base_result) + _convergence_warning(not_converged, total)}


# ---------- statistics (pure, hand-checkable) ----------
def percentile(sorted_vals: list[float], q: float) -> float:
    """Linear interpolation between closest ranks (the same convention as NumPy's default)."""
    if len(sorted_vals) == 1:
        return sorted_vals[0]
    pos = q / 100 * (len(sorted_vals) - 1)
    lo = int(math.floor(pos))
    hi = min(lo + 1, len(sorted_vals) - 1)
    return sorted_vals[lo] + (pos - lo) * (sorted_vals[hi] - sorted_vals[lo])


def stats(values: list[float]) -> dict:
    n = len(values)
    s = sorted(values)
    mean = sum(values) / n
    std = math.sqrt(sum((v - mean) ** 2 for v in values) / (n - 1)) if n > 1 else 0.0
    return {"n": n, "mean": rnd(mean), "std": rnd(std), "min": rnd(s[0]), "p5": rnd(percentile(s, 5)),
            "p25": rnd(percentile(s, 25)), "p50": rnd(percentile(s, 50)), "p75": rnd(percentile(s, 75)),
            "p95": rnd(percentile(s, 95)), "max": rnd(s[-1])}


def pearson(xs: list[float], ys: list[float]) -> float | None:
    n = len(xs)
    mx, my = sum(xs) / n, sum(ys) / n
    sxx = sum((x - mx) ** 2 for x in xs)
    syy = sum((y - my) ** 2 for y in ys)
    if sxx < 1e-18 or syy < 1e-18:
        return None
    return rnd(sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / math.sqrt(sxx * syy))


def histogram(values: list[float], bins: int = 10) -> dict:
    lo, hi = min(values), max(values)
    if hi - lo < 1e-12:
        return {"edges": [rnd(lo), rnd(hi)], "counts": [len(values)]}
    width = (hi - lo) / bins
    counts = [0] * bins
    for v in values:
        counts[min(int((v - lo) / width), bins - 1)] += 1
    return {"edges": [rnd(lo + i * width) for i in range(bins + 1)], "counts": counts}


# ---------- Monte Carlo ----------
def check_distribution(kind: str, d: dict) -> str | None:
    t = d.get("type")
    if t not in ("uniform", "triangular"):
        return "the distribution must be 'uniform' or 'triangular'"
    nums = [d.get("low"), d.get("high")] + ([d.get("mode")] if t == "triangular" else [])
    if not all(_is_number(x) for x in nums):
        return "the distribution needs numeric bounds" + (" and a mode" if t == "triangular" else "")
    if not d["low"] < d["high"]:
        return "low must be below high"
    if t == "triangular" and not d["low"] <= d["mode"] <= d["high"]:
        return "the mode must lie between low and high"
    for x in nums:
        if (msg := check_value(kind, x)):
            return msg
    return None


def sample(d: dict, u: float) -> float:
    """Inverse-CDF sampling from one uniform draw u in [0, 1). Explicit, so results do not depend on the Python version."""
    low, high = d["low"], d["high"]
    if d["type"] == "uniform":
        return low + (high - low) * u
    mode = d["mode"]
    c = (mode - low) / (high - low)
    if u < c:
        return low + math.sqrt(u * (high - low) * (mode - low))
    return high - math.sqrt((1 - u) * (high - low) * (high - mode))


def draw(d: dict, u: float) -> float:
    """One sampled value, rounded to 6 decimals and kept inside [low, high].

    The rounded number is the one that is both run and stored, so a stored sample can be re-run exactly.
    """
    return min(max(rnd(sample(d, u)), d["low"]), d["high"])


def run_monte_carlo(nodes, edges, events, params: list[dict], *, seed: int, runs: int,
                    max_seconds: float = MAX_ANALYSIS_SECONDS, clock=time.monotonic) -> dict:
    """params: [{kind, target_id, distribution}]. All parameters are drawn together in every run."""
    errors: list[str] = []
    if not MIN_MC_RUNS <= runs <= MAX_MC_RUNS:
        errors.append(f"Choose between {MIN_MC_RUNS} and {MAX_MC_RUNS} runs.")
    if not 1 <= len(params) <= MAX_PARAMETERS:
        errors.append(f"Choose between 1 and {MAX_PARAMETERS} parameters.")
    infos, seen = [], set()
    for p in params:
        key = (p["kind"], p["target_id"])
        if key in seen:
            errors.append("The same parameter is listed twice.")
            continue
        seen.add(key)
        try:
            info = describe_parameter(p["kind"], p["target_id"], nodes, edges, events)
        except AnalysisInputError as exc:
            errors += exc.messages
            continue
        if (msg := check_distribution(p["kind"], p["distribution"])):
            errors.append(f"{info['label']}: {msg}.")
        infos.append(info)
    if errors:
        raise AnalysisInputError(errors)

    start = clock()
    base_result = _run(nodes, edges, events, "Baseline")
    base_metrics, base_levels = extract(base_result)
    not_converged = 0 if base_result["solver"]["converged"] else 1
    rng = random.Random(seed)
    samples, outputs, node_hits = [], [], {}
    names = {n["id"]: n["name"] for n in nodes}
    for i in range(runs):
        _check_time(start, max_seconds, clock)
        values = [draw(p["distribution"], rng.random()) for p in params]  # fixed order: parameter 1, 2, ...
        n, e, ev = nodes, edges, events
        for p, v in zip(params, values):
            n, e, ev = apply_parameter(n, e, ev, p["kind"], p["target_id"], v)
        result = _run(n, e, ev, f"Run {i + 1}")
        not_converged += not result["solver"]["converged"]
        metrics, _ = extract(result)
        outputs.append(metrics)
        samples.append({"run": i + 1, "values": values, "impact_score": metrics["impact_score"]})
        for r in result["node_results"]:
            h = node_hits.setdefault(r["node_id"], {"worse": 0, "failed": 0, "level": 0.0})
            h["worse"] += r["trend"] == "worse"
            h["failed"] += r["trend"] == "worse" and r["state"] in ("failed", "maintenance")
            h["level"] += r["level"]

    def series(key):
        return [o[key] for o in outputs]

    scores = series("impact_score")
    unserved_keys = sorted({k for o in outputs for k in o["unserved"]})
    restored = [o["recovered_at"] for o in outputs if o["recovered_at"] is not None]
    node_rows = sorted(
        ({"node_id": nid, "name": names.get(nid, str(nid)), "share_affected": rnd(h["worse"] / runs),
          "share_failed": rnd(h["failed"] / runs), "mean_level": rnd(h["level"] / runs)}
         for nid, h in node_hits.items()),
        key=lambda r: (-r["share_affected"], -r["share_failed"], r["name"]))
    sampled = [[s["values"][j] for s in samples] for j in range(len(params))]
    return {
        "kind": "monte_carlo", "seed": seed, "runs": runs,
        "distributions": [{"kind": p["kind"], "target_id": p["target_id"], "label": info["label"], "unit": info["unit"],
                           "baseline_value": info["baseline"], "distribution": p["distribution"]}
                          for p, info in zip(params, infos)],
        "baseline": {"metrics": base_metrics, "node_levels": base_levels},
        "stats": {
            "impact_score": stats(scores), "affected_nodes": stats(series("affected_nodes")),
            "failed_nodes": stats(series("failed_nodes")), "degraded_nodes": stats(series("degraded_nodes")),
            "impact_hours": stats(series("impact_hours")),
            "unserved": {k: stats([o["unserved"].get(k, 0.0) for o in outputs]) for k in unserved_keys},
            "restored": {"share": rnd(len(restored) / runs), "stats": stats(restored) if restored else None},
        },
        "histogram": histogram(scores),
        "correlations": [{"label": info["label"], "pearson": pearson(sampled[j], scores)}
                         for j, info in enumerate(infos)],
        "nodes": node_rows[:30], "samples": samples, "notes": list(MC_NOTES),
        "warnings": _baseline_warnings(base_result) + _convergence_warning(not_converged, runs + 1),
    }
