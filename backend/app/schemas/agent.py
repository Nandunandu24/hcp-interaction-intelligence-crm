from pydantic import BaseModel
from typing import Optional, Dict, Any

class AgentChatRequest(BaseModel):
    message: str
    session_id: Optional[str] = "demo-session"

class AgentChatResponse(BaseModel):
    message: str
    intent: str
    interaction_data: Optional[Dict[str, Any]] = None
    tool_used: Optional[str] = None
    requires_confirmation: bool = False
    error: Optional[str] = None
