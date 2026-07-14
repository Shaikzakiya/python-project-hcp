from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Interaction, HCP
from app.schemas import InteractionCreate, InteractionUpdate, InteractionOut
from app.agent.tools import log_interaction as log_interaction_tool

router = APIRouter(prefix="/api/interactions", tags=["interactions"])


@router.get("/hcps")
def list_hcps(db: Session = Depends(get_db)):
    return db.query(HCP).all()


@router.post("", response_model=InteractionOut)
def create_interaction(payload: InteractionCreate, db: Session = Depends(get_db)):
    """Structured-form path: still routes through the same log_interaction
    tool used by the chat agent, so both paths share one code path and one
    LLM-driven summarization/extraction step."""
    result_json = log_interaction_tool.invoke({
        "hcp_id": payload.hcp_id,
        "raw_notes": payload.notes,
        "interaction_type": payload.interaction_type,
        "rep_id": payload.rep_id,
        "source": "form",
    })
    import json
    result = json.loads(result_json)
    interaction = db.query(Interaction).filter(Interaction.id == result["interaction_id"]).first()

    if payload.follow_up_date:
        interaction.follow_up_date = payload.follow_up_date
        interaction.follow_up_notes = payload.follow_up_notes
        db.commit()
        db.refresh(interaction)

    return interaction


@router.get("", response_model=list[InteractionOut])
def list_interactions(hcp_id: str = None, db: Session = Depends(get_db)):
    q = db.query(Interaction)
    if hcp_id:
        q = q.filter(Interaction.hcp_id == hcp_id)
    return q.order_by(Interaction.created_at.desc()).all()


@router.get("/{interaction_id}", response_model=InteractionOut)
def get_interaction(interaction_id: str, db: Session = Depends(get_db)):
    interaction = db.query(Interaction).filter(Interaction.id == interaction_id).first()
    if not interaction:
        raise HTTPException(404, "Interaction not found")
    return interaction


@router.patch("/{interaction_id}", response_model=InteractionOut)
def update_interaction(interaction_id: str, payload: InteractionUpdate, db: Session = Depends(get_db)):
    from app.agent.tools import edit_interaction as edit_interaction_tool
    for field, value in payload.model_dump(exclude_unset=True).items():
        edit_interaction_tool.invoke({
            "interaction_id": interaction_id,
            "field": field,
            "new_value": str(value) if not isinstance(value, str) else value,
        })
    interaction = db.query(Interaction).filter(Interaction.id == interaction_id).first()
    if not interaction:
        raise HTTPException(404, "Interaction not found")
    return interaction
