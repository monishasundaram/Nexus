import logging

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..config import MAX_ANALYSIS_SECONDS, MODEL_VERSION
from ..database import get_db
from ..engine.modifications import ModificationError
from ..engine.sensitivity import (AnalysisInputError, AnalysisLimitError, list_parameters, run_monte_carlo,
                                  run_sweep)
from ..models import Analysis, Scenario, utcnow
from ..schemas import MonteCarloIn, SweepIn
from .common import commit
from .scenarios import get_scenario_or_404
from .simulations import _apply_intervention, _snapshot

router = APIRouter()
log = logging.getLogger("nexus")

KEEP_FROM_SNAPSHOT = ("environment", "scenario", "nodes", "edges", "events", "base_hash", "modification_labels")


def _effective_snapshot(db: Session, scenario: Scenario) -> dict:
    """The graph and events of a FINAL scenario version, with its interventions applied (on copies)."""
    if scenario.status != "final":
        raise HTTPException(409, "Finalize this scenario version before analysing it, "
                                 "so the analysis stays tied to an exact version.")
    snap = _snapshot(db, scenario)
    try:
        _apply_intervention(snap, scenario.modifications or [])
    except ModificationError as exc:
        raise HTTPException(422, f"The scenario cannot be analysed: {exc}")
    return {k: snap[k] for k in KEEP_FROM_SNAPSHOT if k in snap}


def _head(a: Analysis, scenario_name: str | None = None) -> dict:
    snap = a.snapshot or {}
    return {"id": a.id, "scenario_id": a.scenario_id,
            "scenario_name": scenario_name or snap.get("scenario", {}).get("name"),
            "scenario_version": a.scenario_version, "kind": a.kind, "status": a.status,
            "model_version": a.model_version, "error_summary": a.error_summary,
            "created_at": a.created_at.isoformat(),
            "completed_at": a.completed_at.isoformat() if a.completed_at else None}


def _summary(a: Analysis) -> dict:
    row, res = _head(a), a.result
    if res is None:
        row["headline"] = None
    elif a.kind == "sweep":
        top = res["ranking"][0] if res["ranking"] else None
        row["headline"] = {"parameters": len(res["parameters"]), "runs": res["runs"],
                           "top_parameter": top["label"] if top else None,
                           "top_score_range": top["score_range"] if top else None}
    else:
        s = res["stats"]["impact_score"]
        row["headline"] = {"parameters": len(res["distributions"]), "runs": res["runs"], "seed": res["seed"],
                           "score_mean": s["mean"], "score_p5": s["p5"], "score_p95": s["p95"]}
    return row


def _present(a: Analysis) -> dict:
    snap = a.snapshot
    return {**_head(a), "config": a.config, "result": a.result,
            "environment": snap["environment"], "scenario": snap["scenario"],
            "nodes": [{"id": n["id"], "name": n["name"], "category": n["category"]} for n in snap["nodes"]]}


def _get_or_404(db: Session, aid: int) -> Analysis:
    a = db.get(Analysis, aid)
    if a is None:
        raise HTTPException(404, "Analysis not found")
    return a


def _record_failure(db: Session, scenario: Scenario, kind: str, config: dict, snap: dict, message: str) -> None:
    db.add(Analysis(scenario_id=scenario.id, scenario_version=scenario.version, kind=kind, status="failed",
                    config=config, snapshot=snap, result=None, model_version=MODEL_VERSION,
                    error_summary=message[:500], completed_at=utcnow()))
    commit(db)


def _execute(db: Session, scenario: Scenario, kind: str, config: dict, runner) -> dict:
    snap = _effective_snapshot(db, scenario)
    try:
        result = runner(snap)
    except AnalysisInputError as exc:      # the request is wrong: store nothing
        raise HTTPException(422, "The analysis cannot run: " + "; ".join(exc.messages))
    except AnalysisLimitError as exc:      # the request is too big: keep a failed row so the attempt is visible
        _record_failure(db, scenario, kind, config, snap, str(exc))
        raise HTTPException(422, str(exc))
    except Exception:
        log.exception("Unexpected error in %s analysis of scenario %s", kind, scenario.id)
        _record_failure(db, scenario, kind, config, snap, "Unexpected internal error during the analysis.")
        raise HTTPException(500, "The analysis failed unexpectedly. Nothing was changed.")
    row = Analysis(scenario_id=scenario.id, scenario_version=scenario.version, kind=kind, status="completed",
                   config=config, snapshot=snap, result=result, model_version=MODEL_VERSION,
                   completed_at=utcnow())
    db.add(row)
    commit(db)
    db.refresh(row)
    return _present(row)


@router.get("/scenarios/{sid}/parameters")
def get_parameters(sid: int, db: Session = Depends(get_db)):
    snap = _effective_snapshot(db, get_scenario_or_404(db, sid))
    return list_parameters(snap["nodes"], snap["edges"], snap["events"])


@router.post("/scenarios/{sid}/sensitivity", status_code=201)
def run_sensitivity(sid: int, body: SweepIn, db: Session = Depends(get_db)):
    scenario = get_scenario_or_404(db, sid)
    config = body.model_dump()
    return _execute(db, scenario, "sweep", config, lambda snap: run_sweep(
        snap["nodes"], snap["edges"], snap["events"], config["parameters"], max_seconds=MAX_ANALYSIS_SECONDS))


@router.post("/scenarios/{sid}/monte-carlo", status_code=201)
def run_uncertainty(sid: int, body: MonteCarloIn, db: Session = Depends(get_db)):
    scenario = get_scenario_or_404(db, sid)
    config = body.model_dump(exclude_none=True)
    return _execute(db, scenario, "monte_carlo", config, lambda snap: run_monte_carlo(
        snap["nodes"], snap["edges"], snap["events"], config["parameters"], seed=config["seed"],
        runs=config["runs"], max_seconds=MAX_ANALYSIS_SECONDS))


@router.get("/analyses")
def list_analyses(scenario_id: int | None = None, limit: int = Query(50, ge=1, le=200), db: Session = Depends(get_db)):
    q = select(Analysis).order_by(Analysis.created_at.desc(), Analysis.id.desc()).limit(limit)
    if scenario_id is not None:
        q = q.where(Analysis.scenario_id == scenario_id)
    return [_summary(a) for a in db.scalars(q)]


@router.get("/analyses/{aid}")
def get_analysis(aid: int, db: Session = Depends(get_db)):
    return _present(_get_or_404(db, aid))


@router.delete("/analyses/{aid}", status_code=204)
def delete_analysis(aid: int, db: Session = Depends(get_db)):
    db.delete(_get_or_404(db, aid))
    commit(db)
