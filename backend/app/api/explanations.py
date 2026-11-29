import logging

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import assistant
from ..database import get_db
from ..engine.narrative import KIND_LABEL, ExplainError, collect_facts, explain
from ..models import AIExplanation
from ..schemas import ExplainIn
from .common import commit
from .context import gather
from .simulations import get_simulation_or_404

router = APIRouter()
log = logging.getLogger("nexus")
META = "_meta"  # first item of source_refs: how the answer was made. The rest are the facts it used.


def _present(row: AIExplanation) -> dict:
    meta = next((i for i in row.source_refs if i.get("ref") == META), {})
    return {"id": row.id, "simulation_id": row.simulation_id, "question": row.question, "kind": meta.get("kind"),
            "mode": meta.get("mode", "deterministic"), "paragraphs": meta.get("paragraphs", []), "notes": meta.get("notes", []),
            "facts": [i for i in row.source_refs if i.get("ref") != META], "created_at": row.created_at.isoformat()}


@router.get("/explain/status")
def explain_status():
    return assistant.status()


@router.post("/simulations/{sim_id}/explain", status_code=201)
def explain_simulation(sim_id: int, body: ExplainIn, db: Session = Depends(get_db)):
    sim = get_simulation_or_404(db, sim_id)
    if sim.status != "completed":
        raise HTTPException(409, "Only a completed simulation can be explained.")
    ai = assistant.status()["enabled"]
    text = (body.question or "").strip()
    if body.kind == "question":
        if not text:
            raise HTTPException(422, "Type a question.")
        if not (body.use_ai and ai):
            raise HTTPException(422, "Free-text questions need the AI assistant, which is not enabled. Choose one of the built-in questions.")
    payload, analyses, comparisons = gather(db, sim)
    if body.kind == "compare":
        comparisons = [c for c in comparisons if c["id"] == body.comparison_id]
    book = collect_facts(payload, analyses, comparisons, body.node_id)
    base_kind = "summary" if body.kind == "question" else body.kind
    try:
        answer = explain(base_kind, book, payload, analyses, body.node_id, comparisons)
    except ExplainError as exc:
        raise HTTPException(422, str(exc))

    if body.kind == "node":
        name = next(n["name"] for n in payload["result"]["node_results"] if n["node_id"] == body.node_id)
        question = f"Why was '{name}' affected?"
    else:
        question = text if body.kind == "question" else KIND_LABEL[body.kind]
    mode, notes = "deterministic", list(answer["notes"])
    if body.use_ai and not ai:
        notes.append("The AI assistant is not configured on the server, so the built-in explanation is shown.")
    elif body.use_ai:
        ai_answer, reason = assistant.answer_with_ai(question, book.facts)
        if ai_answer:
            answer, mode = ai_answer, "ai"
            notes.append("Worded by an AI model from the numbered facts. Every number was checked against the facts; "
                         "the facts, not the wording, are the source.")
        else:
            notes.append(f"{reason} The built-in explanation is shown instead.")
    used = sorted({r for p in answer["paragraphs"] for r in p["refs"]}, key=lambda r: int(r[1:]))
    facts = book.by_refs(used)
    meta = {"ref": META, "kind": body.kind, "mode": mode, "notes": notes, "paragraphs": answer["paragraphs"]}
    row = AIExplanation(simulation_id=sim.id, question=question[:2000],
                        answer="\n\n".join(p["text"] for p in answer["paragraphs"]), source_refs=[meta, *facts])
    db.add(row)
    commit(db)
    db.refresh(row)
    return _present(row)


@router.get("/simulations/{sim_id}/explanations")
def list_explanations(sim_id: int, db: Session = Depends(get_db)):
    get_simulation_or_404(db, sim_id)
    rows = db.scalars(select(AIExplanation).where(AIExplanation.simulation_id == sim_id)
                      .order_by(AIExplanation.id.desc()).limit(30))
    return [_present(r) for r in rows]


@router.delete("/explanations/{eid}", status_code=204)
def delete_explanation(eid: int, db: Session = Depends(get_db)):
    row = db.get(AIExplanation, eid)
    if row is None:
        raise HTTPException(404, "Explanation not found")
    db.delete(row)
    commit(db)
