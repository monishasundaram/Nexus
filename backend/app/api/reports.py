import logging

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Report, utcnow
from ..reports import storage
from ..reports.build import build_report
from ..reports.render import render_csv, render_json, render_pdf
from ..schemas import ReportIn
from .common import commit
from .context import gather
from .simulations import get_simulation_or_404

router = APIRouter()
log = logging.getLogger("nexus")
RENDER = {"json": render_json, "csv": render_csv, "pdf": render_pdf}


def _present(r: Report) -> dict:
    p = storage.path_for(r.storage_ref)
    return {"id": r.id, "simulation_id": r.simulation_id, "format": r.format, "created_at": r.created_at.isoformat(),
            "size_bytes": p.stat().st_size if p else None, "available": p is not None,
            "download_url": f"/api/reports/{r.id}/download"}


def _build(db: Session, sim_id: int) -> tuple[dict, object]:
    sim = get_simulation_or_404(db, sim_id)
    if sim.status != "completed":
        raise HTTPException(409, "Only a completed simulation has results to report.")
    payload, analyses, comparisons = gather(db, sim)
    return build_report(payload, analyses, comparisons, utcnow().isoformat()), sim


@router.get("/simulations/{sim_id}/report")
def preview_report(sim_id: int, db: Session = Depends(get_db)):
    """The report as it would be written now (nothing is stored)."""
    return _build(db, sim_id)[0]


@router.post("/simulations/{sim_id}/reports", status_code=201)
def create_report(sim_id: int, body: ReportIn, db: Session = Depends(get_db)):
    report, sim = _build(db, sim_id)
    try:
        data = RENDER[body.format](report)
    except Exception:
        log.exception("Report rendering failed for simulation %s (%s)", sim_id, body.format)
        raise HTTPException(500, "The report could not be generated. Nothing was saved.")
    keep = {r for r in db.scalars(select(Report.storage_ref))}
    storage.purge_orphans(keep)               # tidy files left behind by deleted simulations
    ref = storage.new_ref(body.format)
    storage.write(ref, data)
    row = Report(simulation_id=sim.id, format=body.format, storage_ref=ref)
    try:
        db.add(row)
        commit(db)
    except Exception:
        storage.remove(ref)                   # no row, so no file
        raise
    db.refresh(row)
    return _present(row)


@router.get("/simulations/{sim_id}/reports")
def list_reports(sim_id: int, db: Session = Depends(get_db)):
    get_simulation_or_404(db, sim_id)
    rows = db.scalars(select(Report).where(Report.simulation_id == sim_id).order_by(Report.id.desc()))
    return [_present(r) for r in rows]


def _get_or_404(db: Session, rid: int) -> Report:
    r = db.get(Report, rid)
    if r is None:
        raise HTTPException(404, "Report not found")
    return r


@router.get("/reports/{rid}/download")
def download_report(rid: int, db: Session = Depends(get_db)):
    r = _get_or_404(db, rid)
    path = storage.path_for(r.storage_ref)
    if path is None:
        raise HTTPException(404, "The report file is no longer available. Generate it again.")
    name = f"nexus-simulation-{r.simulation_id}-report-{r.id}.{r.format}"
    return FileResponse(path, media_type=storage.MEDIA[r.format], filename=name,
                        headers={"X-Content-Type-Options": "nosniff", "Cache-Control": "no-store"})


@router.delete("/reports/{rid}", status_code=204)
def delete_report(rid: int, db: Session = Depends(get_db)):
    r = _get_or_404(db, rid)
    ref = r.storage_ref
    db.delete(r)
    commit(db)
    storage.remove(ref)
