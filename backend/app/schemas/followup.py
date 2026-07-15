from pydantic import BaseModel
from datetime import date, datetime
from typing import Optional
from app.schemas.hcp import HCP

class FollowUpBase(BaseModel):
    interaction_id: Optional[int] = None
    hcp_id: int
    description: str
    due_date: date
    priority: Optional[str] = "Medium"  # High, Medium, Low
    status: Optional[str] = "Pending"  # Pending, Completed, Cancelled

class FollowUpCreate(FollowUpBase):
    pass

class FollowUp(FollowUpBase):
    id: int
    created_at: datetime
    hcp: Optional[HCP] = None

    class Config:
        from_attributes = True
