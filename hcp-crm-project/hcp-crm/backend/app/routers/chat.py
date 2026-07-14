from fastapi import APIRouter

from app.schemas import ChatMessage, ChatResponse
from app.agent.graph import run_agent

router = APIRouter(prefix="/api/chat", tags=["chat"])

# In-memory session store: {session_id: [langchain messages]}
# Swap for Redis/DB-backed storage in production.
_SESSIONS: dict = {}


@router.post("", response_model=ChatResponse)
def chat(payload: ChatMessage):
    prior = _SESSIONS.get(payload.session_id, [])
    result = run_agent(
        user_message=payload.message,
        hcp_id=payload.hcp_id,
        rep_id=payload.rep_id,
        prior_messages=prior,
    )
    _SESSIONS[payload.session_id] = result["messages"]

    return ChatResponse(
        reply=result["reply"],
        tool_calls=result["tool_calls"],
        interaction_id=result["interaction_id"],
    )


@router.delete("/{session_id}")
def clear_session(session_id: str):
    _SESSIONS.pop(session_id, None)
    return {"status": "cleared"}
