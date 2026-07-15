from pydantic import BaseModel
from datetime import datetime
from typing import Optional

class HCPBase(BaseModel):
    hcp_code: str
    name: str
    specialty: Optional[str] = None
    organization: Optional[str] = None

class HCPCreate(HCPBase):
    pass

class HCP(HCPBase):
    id: int
    created_at: datetime

    class Config:
        from_attributes = True
