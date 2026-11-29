"""Deterministic explanations of a stored simulation. Pure Python, no AI, no randomness.

Everything an explanation says is first written down as a numbered FACT taken from persisted results ("F1", "F2", ...).
The built-in explainer prints facts; the optional AI assistant may only reword the same facts and must cite them.
"""
from .rules import EPS

KINDS = ("summary", "node", "chains", "limitations", "sensitivity", "suggestions", "compare")
KIND_LABEL = {
    "summary": "Summarize this simulation",
    "node": "Why was this node affected?",
    "chains": "Trace the main dependency chains",
    "limitations": "Explain the model's limitations",
    "sensitivity": "Which assumptions look sensitive?",
    "suggestions": "Suggest scenarios to test next",
    "compare": "Explain a comparison",
}


class ExplainError(ValueError):
    """The request cannot be explained from the stored data (for example an unknown node)."""


def fmt(x) -> str:
    """Up to 3 decimals, no trailing zeros: 0.4552 -> '0.455', 470.0 -> '470'."""
    if isinstance(x, bool) or x is None:
        return str(x)
    s = f"{round(float(x), 3):.3f}".rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


def pct(x: float) -> str:
    return f"{round(x * 100)}%"


class FactBook:
    def __init__(self) -> None:
        self.facts: list[dict] = []

    def add(self, topic: str, text: str) -> str:
        ref = f"F{len(self.facts) + 1}"
        self.facts.append({"ref": ref, "topic": topic, "text": text})
        return ref

    def refs(self, *topics: str) -> list[str]:
        return [f["ref"] for f in self.facts if f["topic"] in topics]

    def get(self, *topics: str) -> list[dict]:
        return [f for f in self.facts if f["topic"] in topics]

    def by_refs(self, refs: list[str]) -> list[dict]:
        wanted = set(refs)
        return [f for f in self.facts if f["ref"] in wanted]


def _analysis_facts(book: FactBook, analyses: list[dict]) -> None:
    if not analyses:
        book.add("sens", "No sensitivity or uncertainty analysis has been run on this scenario version.")
        return
    for a in analyses:
        r = a["result"]
        if r["kind"] == "sweep":
            for p in r["parameters"]:
                s = p["summary"]
                unit = f" {p['unit']}" if p["unit"] and p["unit"] != "%" else p["unit"]
                vals = [pt["value"] for pt in p["points"]]
                text = (f"Sweep #{a['id']}: {p['label']} was tested from {fmt(min(vals))} to {fmt(max(vals))}{unit}; "
                        f"the impact score ranged from {fmt(s['score_min'])} to {fmt(s['score_max'])} "
                        f"(range {fmt(s['score_range'])}, trend {s['trend']}).")
                if s["largest_step"]:
                    lo, hi = s["largest_step"]["between"]
                    text += (f" The largest change between neighbouring tested values was {fmt(s['largest_step']['score_change'])} "
                             f"between {fmt(lo)} and {fmt(hi)}.")
                book.add("sens", text)
            book.add("sens", f"Sweep #{a['id']} ranks parameters only within the ranges that were chosen; it is not a ranking of real-world importance.")
        else:
            s = r["stats"]["impact_score"]
            book.add("sens", f"Monte Carlo #{a['id']} (seed {r['seed']}, {r['runs']} runs, user-chosen input ranges): impact score "
                             f"mean {fmt(s['mean'])}, 5th to 95th percentile {fmt(s['p5'])} to {fmt(s['p95'])}, "
                             f"min {fmt(s['min'])}, max {fmt(s['max'])} across the sampled runs.")
            for c in r["correlations"]:
                if c["pearson"] is not None:
                    book.add("sens", f"Monte Carlo #{a['id']}: correlation of '{c['label']}' with the impact score was {fmt(c['pearson'])} across the sampled runs.")
            book.add("sens", f"Monte Carlo #{a['id']} used assumed ranges, so its statistics are not real-world probabilities.")


def collect_facts(payload: dict, analyses: list[dict] | None = None, comparisons: list[dict] | None = None,
                  node_id: int | None = None, max_nodes: int = 30) -> FactBook:
    """All facts for one stored simulation. `payload` is the shape produced by api.comparisons.load_payloads."""
    book, res, snap = FactBook(), payload["result"], payload["snapshot"]
    m = res["metrics"]
    book.add("scenario", f"Simulation #{payload['id']} ran scenario '{payload['scenario_name']}' v{payload['scenario_version']} "
                         f"on environment '{payload['environment_name']}' with model version {payload['model_version']}.")
    for e in res["events"]:
        dur = f", lasting {fmt(e['duration'])} h" if e.get("duration") is not None else ""
        book.add("event", f"Event: {e['label']}{dur}.")
    for label in snap.get("modification_labels", []):
        book.add("mod", f"Intervention in this scenario version: {label}.")
    book.add("metrics", f"The peak impact score was {fmt(m['impact_score'])} (a modelled index from 0 to 1, not a probability), reached at t={fmt(m['peak_time'])} h.")
    book.add("metrics", f"{m['affected_nodes']} of {m['total_nodes']} nodes were affected: {m['direct_nodes']} directly and "
                        f"{m['indirect_nodes']} indirectly; {m['failed_nodes']} failed and {m['degraded_nodes']} degraded.")
    if m["affected_categories"]:
        book.add("metrics", "Affected categories: " + ", ".join(m["affected_categories"]) + ".")
    if m["recovered_at"] is not None:
        book.add("metrics", f"After the peak, the modelled impact score first returned to zero at t={fmt(m['recovered_at'])} h.")
    else:
        book.add("metrics", "No later time step in the run returned the impact score to zero.")
    book.add("metrics", f"Impact-hours (impact score multiplied by duration, up to the last change) were {fmt(m['impact_hours'])}.")
    for k, v in res["unserved"].items():
        book.add("unserved", f"Unserved {k}: {fmt(v['baseline'])} in the baseline and {fmt(v['scenario'])} in the scenario.")

    nodes = {n["node_id"]: n for n in res["node_results"]}
    traces = {t["node_id"]: t for t in res["traces"]}
    worst = sorted((n for n in nodes.values() if n["delta"] < -EPS), key=lambda n: (n["delta"], n["name"]))
    for n in worst[:5]:
        book.add("top", f"'{n['name']}': service level {pct(n['baseline_level'])} -> {pct(n['level'])} "
                        f"(state {n['baseline_state']} -> {n['state']}, classified {n['impact']}).")
    shown = [n["node_id"] for n in worst[:max_nodes]]
    if node_id is not None and node_id in nodes and node_id not in shown:
        shown.append(node_id)
    for nid in shown:
        n = nodes[nid]
        book.add(f"node:{nid}", f"'{n['name']}' ({n['category']}): service level {pct(n['baseline_level'])} -> {pct(n['level'])}, "
                                f"state {n['baseline_state']} -> {n['state']}, classified {n['impact']}, trend {n['trend']}.")
        if n["absorbed"]:
            book.add(f"node:{nid}", f"An event targeted '{n['name']}', but its service level did not change, so the effect was absorbed.")
        t = traces.get(nid)
        if t:
            book.add(f"node:{nid}", t["explanation"])
            if len(t["path_names"]) > 1:
                book.add(f"node:{nid}", "Dependency path: " + " -> ".join(t["path_names"]) + ".")
    long_paths = sorted((t for t in res["traces"] if len(t["path_names"]) >= 3),
                        key=lambda t: (-len(t["path_names"]), t["node_name"]))[:3]
    for t in long_paths:
        book.add("chain", "Dependency chain: " + " -> ".join(t["path_names"]) + f" ({len(t['path_names']) - 1} steps; "
                                                                               f"'{t['node_name']}' ends at {pct(t['level'])} service).")
    for a in res.get("assumptions", []):
        book.add("assumption", f"Model assumption: {a}")
    for lim in res.get("limitations", []):
        book.add("limitation", f"Model limitation: {lim}")
    if res.get("formula"):
        book.add("limitation", f"Impact score formula: {res['formula']}")
    for a in snap["scenario"].get("assumptions", []):
        book.add("assumption", f"Scenario assumption entered by the user: {a}")
    for w in res.get("warnings", []):
        if w["level"] in ("warning", "error"):
            book.add("warning", f"Warning ({w['source']}): {w['message']}")
    _analysis_facts(book, analyses or [])
    for c in comparisons or []:
        ids = ", ".join(f"#{s['id']}" for s in c["simulations"])
        book.add("cmp", f"Comparison #{c['id']} covers simulations {ids}; the first is the reference.")
        for ex in c["explanations"]:
            book.add("cmp", ex["headline"])
            for d in ex["details"][:4]:
                book.add("cmp", d)
        for w in c["warnings"]:
            book.add("cmp", f"Comparison warning: {w['message'] if isinstance(w, dict) else w}")
    return book


def _block(book: FactBook, refs: list[str], intro: str | None = None) -> list[dict]:
    out = [{"text": intro, "refs": []}] if intro else []
    out += [{"text": f["text"], "refs": [f["ref"]]} for f in book.by_refs(refs)]
    return out


def _suggestions(book: FactBook, payload: dict, analyses: list[dict]) -> list[dict]:
    res, out = payload["result"], []
    nodes = res["node_results"]
    unserved_refs = {f["text"].split(":")[0]: f["ref"] for f in book.get("unserved")}
    for k, v in res["unserved"].items():
        if v["scenario"] > v["baseline"] + EPS:
            cat = k.split(" ")[0]
            hit = [n for n in nodes if n["impact"] == "direct" and n["category"] == cat]
            if hit:
                names = ", ".join(f"'{n['name']}'" for n in hit[:2])
                out.append({"text": f"Idea to test: an intervention for {names} (for example a backup supply or more capacity), "
                                    f"because unserved {k} rose from {fmt(v['baseline'])} to {fmt(v['scenario'])} in this run.",
                            "refs": [unserved_refs[f"Unserved {k}"]]})
    events = res["events"]
    if events and not any(e["type"] == "recovery" for e in events):
        out.append({"text": "Idea to test: add a recovery event, to see how the time of recovery changes the impact-hours.",
                    "refs": book.refs("event")[:1]})
    if len(events) >= 2 and len({e["start_time"] for e in events}) == 1:
        out.append({"text": "Idea to test: stagger the start times of the events, to see whether timing changes the peak.",
                    "refs": book.refs("event")[:2]})
    if not analyses:
        direct = [n for n in nodes if n["impact"] == "direct"]
        target = f"the capacity of '{direct[0]['name']}'" if direct else "a capacity or demand value you are unsure about"
        out.append({"text": f"Idea to test: run a sensitivity sweep on {target}, because no analysis exists for this scenario version.",
                    "refs": book.refs("sens")[:1]})
    else:
        for a in analyses:
            for p in (a["result"].get("parameters") or []):
                st = p["summary"]["largest_step"]
                if st:
                    out.append({"text": f"Idea to test: sweep '{p['label']}' again with finer values between {fmt(st['between'][0])} "
                                        f"and {fmt(st['between'][1])} to locate where the impact score changes most.",
                                "refs": book.refs("sens")[:1]})
                    break
    if not out:
        out.append({"text": "No further scenario ideas follow from the stored results.", "refs": []})
    return out


def explain(kind: str, book: FactBook, payload: dict, analyses: list[dict] | None = None,
            node_id: int | None = None, comparisons: list[dict] | None = None) -> dict:
    """The built-in answer: {'paragraphs': [{'text', 'refs'}], 'notes': [...]}. Raises ExplainError."""
    if kind not in KINDS:
        raise ExplainError(f"Unknown explanation type '{kind}'.")
    base = book.refs("scenario", "event", "mod")
    if kind == "summary":
        paras = _block(book, base + book.refs("metrics", "unserved", "top"), None)
        paras.append({"text": "The impact score is a modelled index, not a probability. All inputs are user-provided or synthetic.", "refs": []})
    elif kind == "node":
        if node_id is None:
            raise ExplainError("Choose a node to explain.")
        known = {n["node_id"] for n in payload["result"]["node_results"]}
        if node_id not in known:
            raise ExplainError(f"Node {node_id} is not part of this simulation.")
        own = book.refs(f"node:{node_id}")
        paras = _block(book, book.refs("event") + own)
        n = next(n for n in payload["result"]["node_results"] if n["node_id"] == node_id)
        if n["impact"] == "none" and not n["absorbed"]:
            paras.append({"text": f"'{n['name']}' is not affected in this simulation: its service level stays at {pct(n['level'])}.", "refs": []})
    elif kind == "chains":
        chain = book.refs("chain")
        paras = _block(book, chain) if chain else [{"text": "No dependency chain of three or more nodes appears in the stored traces.", "refs": []}]
    elif kind == "limitations":
        paras = _block(book, book.refs("limitation", "assumption", "warning"))
    elif kind == "sensitivity":
        paras = _block(book, book.refs("sens"))
        if not analyses:
            paras.append({"text": "There is not enough data to say which assumptions matter most. Run a sensitivity sweep on the Sensitivity page first.", "refs": []})
    elif kind == "suggestions":
        paras = [{"text": "These are ideas to test with the simulator. They are not predictions and say nothing about feasibility or cost.", "refs": []}]
        paras += _suggestions(book, payload, analyses or [])
    else:
        if not comparisons:
            raise ExplainError("Choose a comparison that includes this simulation.")
        paras = _block(book, book.refs("cmp"))
    return {"paragraphs": paras, "notes": []}
