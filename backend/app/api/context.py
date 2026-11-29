"""Everything stored that relates to one simulation: its result, its analyses and the comparisons that include it."""
from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..engine.compare import ComparisonError, compare
from ..models import Analysis, Comparison, Simulation
from .comparisons import load_payloads
from .simulations import _present as present_simulation


def gather(db: Session, sim: Simulation) -> tuple[dict, list[dict], list[dict]]:
    """(payload, analyses, comparisons). Raises 422 if the simulation has no completed result."""
    payload = load_payloads(db, [sim.id])[0]
    payload["result"] = present_simulation(db, sim)["result"]  # the full stored result, incl. assumptions and formula
    analyses = [{"id": a.id, "created_at": a.created_at.isoformat(), "result": a.result}
                for a in db.scalars(select(Analysis).where(
                    Analysis.scenario_id == sim.scenario_id, Analysis.scenario_version == sim.scenario_version,
                    Analysis.status == "completed").order_by(Analysis.id))]
    comparisons = []
    for c in db.scalars(select(Comparison).order_by(Comparison.id.desc()).limit(100)):
        if sim.id not in c.simulation_ids:
            continue
        try:
            comparisons.append({"id": c.id, **compare(load_payloads(db, c.simulation_ids))})
        except (HTTPException, ComparisonError):
            continue  # a compared simulation was deleted, or the pair is no longer comparable: leave it out
    return payload, analyses, comparisons
