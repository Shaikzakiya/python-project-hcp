"""
Five LangGraph tools the HCP-interaction agent can call.

1. log_interaction        - create a new interaction record (uses the LLM
                             to summarize free text + extract entities)
2. edit_interaction        - modify a previously logged interaction
3. get_hcp_history          - retrieve past interactions for an HCP, used
                             for context ("what did we discuss last time?")
4. schedule_follow_up       - set/update a follow-up date & reminder note
5. generate_call_prep_brief - summarize an HCP's history + suggest talking
                             points before a rep's next visit
"""
import json
from datetime import datetime
from langchain_core.tools import tool
from sqlalchemy.orm import Session

from app.database import SessionLocal
from app.models import Interaction, HCP
from app.agent.llm import chat_completion, extract_json


def _db() -> Session:
    return SessionLocal()


# ---------------------------------------------------------------------------
# Tool 1: Log Interaction
# ---------------------------------------------------------------------------
@tool
def log_interaction(hcp_id: str, raw_notes: str, interaction_type: str = "visit",
                     rep_id: str = None, source: str = "chat") -> str:
    """Log a new HCP interaction. Takes raw free-text notes (typed or from
    chat), uses the LLM to produce a structured summary, extract discussed
    products/topics, and infer sentiment, then persists the record.
    Returns a JSON string with the created interaction id and summary."""
    db = _db()
    try:
        prompt = [
            {"role": "system", "content": (
                "You are a life-sciences CRM assistant. Given a field rep's raw "
                "notes about a visit to a healthcare professional (HCP), return "
                "ONLY a JSON object with keys: "
                "'summary' (2-3 sentence professional summary), "
                "'products_discussed' (array of product/drug names mentioned), "
                "'topics' (array of key topics, e.g. 'dosage', 'side effects', 'sample request'), "
                "'sentiment' (one of 'positive', 'neutral', 'negative' reflecting the HCP's receptiveness)."
            )},
            {"role": "user", "content": raw_notes},
        ]
        raw = chat_completion(prompt, json_mode=True)
        parsed = extract_json(raw)

        interaction = Interaction(
            hcp_id=hcp_id,
            rep_id=rep_id,
            interaction_type=interaction_type,
            notes=raw_notes,
            summary=parsed.get("summary", raw_notes[:280]),
            entities={"topics": parsed.get("topics", [])},
            sentiment=parsed.get("sentiment", "neutral"),
            products_discussed=parsed.get("products_discussed", []),
            source=source,
            edit_history=[],
        )
        db.add(interaction)
        db.commit()
        db.refresh(interaction)

        return json.dumps({
            "interaction_id": interaction.id,
            "summary": interaction.summary,
            "sentiment": interaction.sentiment,
            "products_discussed": interaction.products_discussed,
        })
    finally:
        db.close()


# ---------------------------------------------------------------------------
# Tool 2: Edit Interaction
# ---------------------------------------------------------------------------
@tool
def edit_interaction(interaction_id: str, field: str, new_value: str) -> str:
    """Edit a field of a previously logged interaction (e.g. 'notes',
    'interaction_type', 'sentiment', 'products_discussed', 'follow_up_notes').
    Records the change in the interaction's edit_history for auditability.
    Returns a JSON string confirming the update."""
    db = _db()
    try:
        interaction = db.query(Interaction).filter(Interaction.id == interaction_id).first()
        if not interaction:
            return json.dumps({"error": f"interaction {interaction_id} not found"})

        old_value = getattr(interaction, field, None)
        if field == "products_discussed" and isinstance(new_value, str):
            try:
                new_value = json.loads(new_value)
            except Exception:
                new_value = [p.strip() for p in new_value.split(",")]

        setattr(interaction, field, new_value)

        history = interaction.edit_history or []
        history.append({
            "timestamp": datetime.utcnow().isoformat(),
            "field": field,
            "old_value": str(old_value),
            "new_value": str(new_value),
        })
        interaction.edit_history = history

        # Re-summarize if notes changed
        if field == "notes":
            prompt = [
                {"role": "system", "content": "Summarize this HCP interaction note in 2-3 sentences."},
                {"role": "user", "content": new_value},
            ]
            interaction.summary = chat_completion(prompt)

        db.commit()
        db.refresh(interaction)
        return json.dumps({"interaction_id": interaction.id, "updated_field": field, "new_value": str(new_value)})
    finally:
        db.close()


# ---------------------------------------------------------------------------
# Tool 3: Get HCP History
# ---------------------------------------------------------------------------
@tool
def get_hcp_history(hcp_id: str, limit: int = 5) -> str:
    """Retrieve the most recent logged interactions for a given HCP, most
    recent first. Useful for the agent to ground follow-up conversation in
    prior context. Returns a JSON string list of interaction summaries."""
    db = _db()
    try:
        rows = (
            db.query(Interaction)
            .filter(Interaction.hcp_id == hcp_id)
            .order_by(Interaction.created_at.desc())
            .limit(limit)
            .all()
        )
        out = [{
            "interaction_id": r.id,
            "date": r.created_at.isoformat(),
            "type": r.interaction_type,
            "summary": r.summary,
            "sentiment": r.sentiment,
            "products_discussed": r.products_discussed,
        } for r in rows]
        return json.dumps(out)
    finally:
        db.close()


# ---------------------------------------------------------------------------
# Tool 4: Schedule Follow-up
# ---------------------------------------------------------------------------
@tool
def schedule_follow_up(interaction_id: str, follow_up_date: str, follow_up_notes: str = "") -> str:
    """Set or update the follow-up date and reminder note on a logged
    interaction (e.g. 'send updated dosing study in 2 weeks'). follow_up_date
    should be an ISO-8601 date string. Returns a JSON confirmation."""
    db = _db()
    try:
        interaction = db.query(Interaction).filter(Interaction.id == interaction_id).first()
        if not interaction:
            return json.dumps({"error": f"interaction {interaction_id} not found"})
        interaction.follow_up_date = datetime.fromisoformat(follow_up_date)
        interaction.follow_up_notes = follow_up_notes
        db.commit()
        return json.dumps({
            "interaction_id": interaction.id,
            "follow_up_date": follow_up_date,
            "follow_up_notes": follow_up_notes,
        })
    finally:
        db.close()


# ---------------------------------------------------------------------------
# Tool 5: Generate Call-Prep Brief
# ---------------------------------------------------------------------------
@tool
def generate_call_prep_brief(hcp_id: str) -> str:
    """Generate a short AI 'call prep brief' for a rep ahead of their next
    HCP visit: recaps recent interaction history, flags open follow-ups, and
    suggests 2-3 talking points. Returns a JSON string with the brief text."""
    db = _db()
    try:
        hcp = db.query(HCP).filter(HCP.id == hcp_id).first()
        rows = (
            db.query(Interaction)
            .filter(Interaction.hcp_id == hcp_id)
            .order_by(Interaction.created_at.desc())
            .limit(5)
            .all()
        )
        history_text = "\n".join(
            f"- ({r.created_at.date()}) {r.summary} [sentiment: {r.sentiment}]" for r in rows
        ) or "No prior interactions on record."

        prompt = [
            {"role": "system", "content": (
                "You are a life-sciences sales enablement assistant. Given an HCP's "
                "name/specialty and their recent interaction history, write a concise "
                "call-prep brief (under 120 words) with 2-3 suggested talking points "
                "for the rep's next visit."
            )},
            {"role": "user", "content": (
                f"HCP: {hcp.name if hcp else hcp_id}, specialty: {hcp.specialty if hcp else 'unknown'}\n"
                f"Recent history:\n{history_text}"
            )},
        ]
        brief = chat_completion(prompt)
        return json.dumps({"hcp_id": hcp_id, "brief": brief})
    finally:
        db.close()


ALL_TOOLS = [
    log_interaction,
    edit_interaction,
    get_hcp_history,
    schedule_follow_up,
    generate_call_prep_brief,
]
