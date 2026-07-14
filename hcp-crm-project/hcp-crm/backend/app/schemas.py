from datetime import datetime
from typing import Optional, List, Any
from pydantic import BaseModel


class InteractionCreate(BaseModel):
    hcp_id: str
    rep_id: Optional[str] = None
    interaction_type: str = "visit"
    notes: str
    products_discussed: Optional[List[str]] = []
    follow_up_date: Optional[datetime] = None
    follow_up_notes: Optional[str] = None
    source: str = "form"


class InteractionUpdate(BaseModel):
    notes: Optional[str] = None
    interaction_type: Optional[str] = None
    products_discussed: Optional[List[str]] = None
    follow_up_date: Optional[datetime] = None
    follow_up_notes: Optional[str] = None
    sentiment: Optional[str] = None


class InteractionOut(BaseModel):
    id: str
    hcp_id: str
    interaction_type: str
    notes: str
    summary: Optional[str] = None
    entities: Optional[Any] = None
    sentiment: Optional[str] = None
    products_discussed: Optional[Any] = None
    follow_up_date: Optional[datetime] = None
    follow_up_notes: Optional[str] = None
    source: str
    created_at: datetime
    updated_at: datetime
    edit_history: Optional[Any] = None

    class Config:
        from_attributes = True


class ChatMessage(BaseModel):
    session_id: str
    message: str
    hcp_id: Optional[str] = None
    rep_id: Optional[str] = None


class ChatResponse(BaseModel):
    reply: str
    tool_calls: Optional[List[str]] = []
    interaction_id: Optional[str] = None
    state: Optional[Any] = None
