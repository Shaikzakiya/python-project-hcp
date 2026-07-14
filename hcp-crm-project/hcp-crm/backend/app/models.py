import uuid
from datetime import datetime

from sqlalchemy import Column, String, Text, DateTime, ForeignKey, JSON, Enum
import enum

from app.database import Base


def gen_uuid():
    return str(uuid.uuid4())


class InteractionType(str, enum.Enum):
    VISIT = "visit"
    CALL = "call"
    EMAIL = "email"
    EVENT = "event"
    SAMPLE_DROP = "sample_drop"


class Sentiment(str, enum.Enum):
    POSITIVE = "positive"
    NEUTRAL = "neutral"
    NEGATIVE = "negative"


class HCP(Base):
    __tablename__ = "hcps"

    id = Column(String(36), primary_key=True, default=gen_uuid)
    name = Column(String(255), nullable=False)
    specialty = Column(String(255))
    hospital = Column(String(255))
    email = Column(String(255))
    phone = Column(String(50))
    created_at = Column(DateTime, default=datetime.utcnow)


class Interaction(Base):
    __tablename__ = "interactions"

    id = Column(String(36), primary_key=True, default=gen_uuid)
    hcp_id = Column(String(36), ForeignKey("hcps.id"), nullable=False)
    rep_id = Column(String(36), nullable=True)  # field rep user id
    interaction_type = Column(Enum(InteractionType), default=InteractionType.VISIT)
    notes = Column(Text)  # raw notes (typed or transcribed from chat)
    summary = Column(Text)  # LLM-generated summary
    entities = Column(JSON)  # LLM-extracted entities: products, topics, sentiment
    sentiment = Column(Enum(Sentiment), default=Sentiment.NEUTRAL)
    products_discussed = Column(JSON)  # list of product names
    follow_up_date = Column(DateTime, nullable=True)
    follow_up_notes = Column(Text, nullable=True)
    source = Column(String(20), default="form")  # "form" or "chat"
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    edit_history = Column(JSON, default=list)  # list of {timestamp, field, old, new}
