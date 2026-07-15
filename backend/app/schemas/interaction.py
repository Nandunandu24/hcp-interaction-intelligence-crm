from pydantic import BaseModel
from datetime import date, time, datetime
from typing import List, Optional, Any, Dict
from app.schemas.hcp import HCP

class SampleDistributed(BaseModel):
    name: str
    quantity: int

class InteractionBase(BaseModel):
    hcp_id: int
    interaction_type: str  # Meeting, Call, Virtual Meeting, Conference, Email
    interaction_date: date
    interaction_time: Optional[time] = None
    attendees: Optional[List[str]] = []
    topics_discussed: Optional[str] = None
    materials_shared: Optional[List[str]] = []
    samples_distributed: Optional[List[SampleDistributed]] = []
    sentiment: Optional[str] = None  # Positive, Neutral, Negative
    outcomes: Optional[str] = None
    follow_up_actions: Optional[str] = None
    ai_summary: Optional[str] = None

class InteractionCreate(InteractionBase):
    pass

class InteractionUpdate(BaseModel):
    hcp_id: Optional[int] = None
    interaction_type: Optional[str] = None
    interaction_date: Optional[date] = None
    interaction_time: Optional[time] = None
    attendees: Optional[List[str]] = None
    topics_discussed: Optional[str] = None
    materials_shared: Optional[List[str]] = None
    samples_distributed: Optional[List[SampleDistributed]] = None
    sentiment: Optional[str] = None
    outcomes: Optional[str] = None
    follow_up_actions: Optional[str] = None
    ai_summary: Optional[str] = None

class Interaction(InteractionBase):
    id: int
    created_at: datetime
    updated_at: datetime
    hcp: Optional[HCP] = None

    class Config:
        from_attributes = True
