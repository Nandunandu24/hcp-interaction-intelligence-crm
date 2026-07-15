from typing import TypedDict, List, Dict, Any, Optional
from langchain_core.messages import BaseMessage

class AgentState(TypedDict):
    messages: List[BaseMessage]
    user_input: str
    intent: str
    interaction_data: Optional[Dict[str, Any]]
    hcp_data: Optional[Dict[str, Any]]
    interaction_id: Optional[int]
    tool_result: Optional[Dict[str, Any]]
    requires_confirmation: bool
    error: Optional[str]
