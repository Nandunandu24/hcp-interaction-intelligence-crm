from fastapi import APIRouter, HTTPException
from app.schemas.agent import AgentChatRequest, AgentChatResponse
from app.agent.graph import graph
from langchain_core.messages import HumanMessage, AIMessage

router = APIRouter(prefix="/api/agent", tags=["Agent"])

@router.post("/chat", response_model=AgentChatResponse)
def agent_chat(request: AgentChatRequest):
    """
    Run the user chat message through the LangGraph StateGraph agent.
    Maintains session state using thread_id checkpointer.
    """
    session_id = request.session_id or "demo-session"
    config = {"configurable": {"thread_id": session_id}}
    
    # We invoke the graph with the new user input.
    input_state = {
        "user_input": request.message,
        "messages": [HumanMessage(content=request.message)]
    }
    
    try:
        # LangGraph automatically loads the state for thread_id, merges input_state, and executes.
        output_state = graph.invoke(input_state, config=config)
        
        # Extract the last AI response message from history
        messages = output_state.get("messages", [])
        ai_message_text = "I processed your request but didn't output a message."
        for msg in reversed(messages):
            if isinstance(msg, AIMessage):
                ai_message_text = msg.content
                break
                
        # Format interaction data for synchronization
        interaction_data = output_state.get("interaction_data") or {}
        hcp_data = output_state.get("hcp_data")
        if hcp_data and interaction_data:
            interaction_data["hcp_id"] = hcp_data.get("id")
            interaction_data["hcp_name"] = hcp_data.get("name")
            
        tool_used = None
        intent = output_state.get("intent", "GENERAL_ASSISTANCE")
        tool_result = output_state.get("tool_result")
        if tool_result:
            tool_used = intent
            
        return AgentChatResponse(
            message=ai_message_text,
            intent=intent,
            interaction_data=interaction_data,
            tool_used=tool_used,
            requires_confirmation=output_state.get("requires_confirmation", False),
            error=output_state.get("error")
        )
    except Exception as e:
        return AgentChatResponse(
            message=f"I encountered an error running the agent workflow: {str(e)}",
            intent="GENERAL_ASSISTANCE",
            error=str(e),
            requires_confirmation=False
        )
