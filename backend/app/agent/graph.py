import re
import json
from typing import Dict, Any, List, Optional
from langchain_core.messages import AIMessage, HumanMessage

from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import MemorySaver

from app.agent.state import AgentState
from app.agent.prompts import INTENT_SYSTEM_PROMPT, EXTRACTION_SYSTEM_PROMPT, RESPONSE_SYSTEM_PROMPT
from app.services.llm_service import get_llm
from app.tools.search_hcp import search_hcp
from app.tools.log_interaction import log_interaction
from app.tools.edit_interaction import edit_interaction
from app.tools.create_followup import create_followup
from app.tools.summarize_interaction import summarize_interaction

# JSON Extraction Helper
def parse_json_from_response(content: str) -> dict:
    content_str = str(content).strip()
    
    def clean_json_str(s):
        s = s.strip()
        # If the string uses single quotes instead of double quotes, try converting it
        if "'" in s and '"' not in s:
            s = s.replace("'", '"')
        return s

    # Try finding JSON block in ```json ... ```
    match = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", content_str, re.DOTALL)
    if match:
        try:
            return json.loads(match.group(1))
        except Exception:
            try:
                return json.loads(clean_json_str(match.group(1)))
            except Exception:
                pass
            
    # Try direct parse
    try:
        return json.loads(content_str)
    except Exception:
        try:
            return json.loads(clean_json_str(content_str))
        except Exception:
            pass
        
    # Try finding any {...}
    match = re.search(r"(\{.*?\})", content_str, re.DOTALL)
    if match:
        try:
            return json.loads(match.group(1))
        except Exception:
            try:
                return json.loads(clean_json_str(match.group(1)))
            except Exception:
                pass
            
    raise ValueError(f"Could not parse JSON from response. Raw response was: {content_str}")

# NODE 1: analyze_intent
def analyze_intent_node(state: AgentState) -> Dict[str, Any]:
    user_input = state.get("user_input", "")
    
    ui_lower = user_input.lower().strip()
    if ui_lower in ["confirm", "confirm log", "yes", "yes log it", "/confirm_log"]:
        if state.get("requires_confirmation") and state.get("interaction_data"):
            return {
                "intent": "LOG_INTERACTION",
                "error": None,
                "tool_result": {"confirmed": True}
            }
            
    try:
        llm = get_llm(temperature=0.0)
        messages = [
            ("system", INTENT_SYSTEM_PROMPT),
            ("user", f"Classify this input: {user_input}")
        ]
        response = llm.invoke(messages)
        parsed = parse_json_from_response(response.content)
        intent = parsed.get("intent", "GENERAL_ASSISTANCE")
        return {
            "intent": intent,
            "error": None,
            "tool_result": None,
            "requires_confirmation": False
        }
    except Exception as e:
        return {
            "intent": "GENERAL_ASSISTANCE",
            "error": str(e),
            "tool_result": None,
            "requires_confirmation": False
        }

# NODE 2: extract_interaction
def extract_interaction_node(state: AgentState) -> Dict[str, Any]:
    intent = state.get("intent")
    user_input = state.get("user_input", "")
    
    if state.get("error"):
        return {}
        
    if intent == "LOG_INTERACTION" and (state.get("tool_result") or {}).get("confirmed"):
        return {}
        
    try:
        llm = get_llm(temperature=0.0)
        
        if intent == "LOG_INTERACTION":
            messages = [
                ("system", EXTRACTION_SYSTEM_PROMPT),
                ("user", f"Extract details from: {user_input}")
            ]
            response = llm.invoke(messages)
            extracted = parse_json_from_response(response.content)
            
            # Search database for HCP mapping
            hcp_name = extracted.get("hcp_name")
            hcp_data = None
            if hcp_name:
                hcp_results = search_hcp.invoke({"query": hcp_name})
                if hcp_results:
                    hcp_data = hcp_results[0]
                    extracted["hcp_id"] = hcp_results[0]["id"]
                    extracted["hcp_name"] = hcp_results[0]["name"]
            
            return {
                "interaction_data": extracted,
                "hcp_data": hcp_data,
                "requires_confirmation": True
            }
            
        elif intent == "EDIT_INTERACTION":
            edit_prompt = (
                "You are an assistant. Extract the field to edit and the new value. "
                "The fields can be: sentiment, topics_discussed, follow_up_actions, outcomes, interaction_type, etc. "
                "Output JSON: {\"updates\": {\"field_name\": \"new_value\"}}"
            )
            messages = [
                ("system", edit_prompt),
                ("user", f"Extract updates from: {user_input}")
            ]
            response = llm.invoke(messages)
            extracted = parse_json_from_response(response.content)
            return {
                "interaction_data": extracted
            }
            
        elif intent == "CREATE_FOLLOWUP":
            followup_prompt = (
                "You are an assistant. Extract the follow-up task details. "
                "Output JSON:\n"
                "{\n"
                '  "description": "Task description",\n'
                '  "due_date": "tomorrow/next week/in two weeks/date string/in 3 days/null",\n'
                '  "due_time": "HH:MM formatted 24-hour time or null",\n'
                '  "priority": "High/Medium/Low",\n'
                '  "hcp_name": "HCP Name if mentioned"\n'
                "}\n"
                "If the user input is a simple command (e.g. 'Schedule the follow up') and contains no specific details, "
                "return a JSON object with empty or null fields. Do not write text sentences."
            )
            messages = [
                ("system", followup_prompt),
                ("user", f"Extract follow-up details from: {user_input}")
            ]
            response = llm.invoke(messages)
            extracted = parse_json_from_response(response.content)
            
            # Map HCP name if extracted
            hcp_name = extracted.get("hcp_name")
            if hcp_name:
                hcp_results = search_hcp.invoke({"query": hcp_name})
                if hcp_results:
                    extracted["hcp_id"] = hcp_results[0]["id"]
                    
            return {
                "interaction_data": extracted
            }
            
        elif intent == "SEARCH_HCP":
            search_prompt = (
                "Extract search query (e.g. HCP name or specialty). "
                "Output JSON: {\"query\": \"search_term\"}"
            )
            messages = [
                ("system", search_prompt),
                ("user", f"Extract search from: {user_input}")
            ]
            response = llm.invoke(messages)
            extracted = parse_json_from_response(response.content)
            return {
                "interaction_data": extracted
            }
            
        elif intent == "SUMMARIZE_INTERACTION":
            return {
                "interaction_data": {}
            }
            
    except Exception as e:
        return {
            "error": f"Extraction failed: {str(e)}"
        }
        
    return {}

# ROUTER: route_tool
def route_tool_edge(state: AgentState) -> str:
    if state.get("error"):
        return "generate_response"
        
    intent = state.get("intent")
    
    if intent == "LOG_INTERACTION":
        is_confirmed = (state.get("tool_result") or {}).get("confirmed")
        if is_confirmed:
            return "execute_tool"
        return "generate_response"
        
    elif intent in ["EDIT_INTERACTION", "SEARCH_HCP", "CREATE_FOLLOWUP", "SUMMARIZE_INTERACTION"]:
        return "execute_tool"
        
    return "generate_response"

# NODE 3: execute_tool
def execute_tool_node(state: AgentState) -> Dict[str, Any]:
    intent = state.get("intent")
    interaction_data = state.get("interaction_data") or {}
    current_int_id = state.get("interaction_id")
    current_hcp_data = state.get("hcp_data")
    
    try:
        if intent == "LOG_INTERACTION":
            # Invoke log_interaction tool
            res = log_interaction.invoke(interaction_data)
            
            if res.get("status") == "success":
                # Save details in context
                return {
                    "tool_result": res,
                    "requires_confirmation": False,
                    "interaction_id": res.get("interaction_id"),
                    "hcp_data": {
                        "id": res["interaction"]["hcp_id"],
                        "name": res["interaction"]["hcp_name"]
                    }
                }
            return {
                "tool_result": res,
                "requires_confirmation": False
            }
            
        elif intent == "EDIT_INTERACTION":
            updates = interaction_data.get("updates", {})
            # Use current interaction ID from context
            res = edit_interaction.invoke({
                "updates": updates,
                "interaction_id": current_int_id
            })
            return {
                "tool_result": res,
                "interaction_id": res.get("interaction_id") if res.get("status") == "success" else current_int_id
            }
            
        elif intent == "SEARCH_HCP":
            query = interaction_data.get("query", state.get("user_input"))
            results = search_hcp.invoke({"query": query})
            return {
                "tool_result": {"status": "success", "hcps": results}
            }
            
        elif intent == "CREATE_FOLLOWUP":
            # Supply context-preserved hcp_id and interaction_id if not present in tool call
            int_id = interaction_data.get("interaction_id") or current_int_id
            hcp_id = interaction_data.get("hcp_id") or (current_hcp_data.get("id") if current_hcp_data else None)
            
            desc = interaction_data.get("description") or "Follow-up"
            due_date = interaction_data.get("due_date") or interaction_data.get("relative_date")
            due_time = interaction_data.get("due_time")
            
            # If date/time not specified in current command, see if we can parse it from the interaction's follow-up actions field
            if int_id:
                from app.database import SessionLocal
                from app.models.interaction import Interaction as InteractionModel
                db = SessionLocal()
                try:
                    db_int = db.query(InteractionModel).filter(InteractionModel.id == int(int_id)).first()
                    if db_int and db_int.follow_up_actions:
                        # If description is a generic placeholder, use the full details from the interaction
                        if desc == "Follow-up" or not desc:
                            desc = db_int.follow_up_actions
                        
                        # Extract date & time if missing
                        if not due_date or not due_time:
                            parse_prompt = (
                                "You are a precise date and time parser.\n"
                                f"Text: \"{db_int.follow_up_actions}\"\n"
                                "Extract the follow-up date (formatted as 'YYYY-MM-DD') and time (formatted as 'HH:MM' 24-hour clock) if mentioned.\n"
                                "Output JSON: {\"date\": \"YYYY-MM-DD or null\", \"time\": \"HH:MM or null\"}"
                            )
                            llm = get_llm(temperature=0.0)
                            resp = llm.invoke([("system", "Return JSON only."), ("user", parse_prompt)])
                            parsed_dt = parse_json_from_response(resp.content)
                            
                            if not due_date and parsed_dt.get("date") and parsed_dt.get("date") != "null":
                                due_date = parsed_dt.get("date")
                            if not due_time and parsed_dt.get("time") and parsed_dt.get("time") != "null":
                                due_time = parsed_dt.get("time")
                except Exception as e:
                    print(f"Failed to inherit follow-up details: {e}")
                finally:
                    db.close()
            
            res = create_followup.invoke({
                "description": desc,
                "hcp_id": hcp_id,
                "interaction_id": int_id,
                "due_date": due_date,
                "due_time": due_time,
                "priority": interaction_data.get("priority") or "Medium"
            })
            return {
                "tool_result": res
            }
            
        elif intent == "SUMMARIZE_INTERACTION":
            from app.database import SessionLocal
            from app.models.interaction import Interaction as InteractionModel
            from app.models.hcp import HCP as HCPModel
            
            db = SessionLocal()
            try:
                # Use current interaction ID if present
                int_id = current_int_id
                if int_id:
                    db_int = db.query(InteractionModel).filter(InteractionModel.id == int(int_id)).first()
                else:
                    db_int = db.query(InteractionModel).order_by(InteractionModel.id.desc()).first()
                
                if not db_int:
                    return {
                        "tool_result": {"status": "error", "message": "No interactions found to summarize."}
                    }
                
                hcp = db.query(HCPModel).filter(HCPModel.id == db_int.hcp_id).first()
                hcp_name = hcp.name if hcp else "the HCP"
                
                summary_text = summarize_interaction.invoke({
                    "hcp_name": hcp_name,
                    "interaction_type": db_int.interaction_type,
                    "topics_discussed": db_int.topics_discussed,
                    "sentiment": db_int.sentiment,
                    "materials_shared": db_int.materials_shared,
                    "samples_distributed": db_int.samples_distributed,
                    "outcomes": db_int.outcomes,
                    "follow_up_actions": db_int.follow_up_actions
                })
                
                return {
                    "tool_result": {
                        "status": "success",
                        "summary": summary_text,
                        "interaction_id": db_int.id,
                        "hcp_name": hcp_name
                    }
                }
            finally:
                db.close()
                
    except Exception as e:
        return {
            "error": f"Tool execution failed: {str(e)}"
        }
        
    return {}

# NODE 4: generate_response
def generate_response_node(state: AgentState) -> Dict[str, Any]:
    intent = state.get("intent")
    error = state.get("error")
    tool_result = state.get("tool_result")
    interaction_data = state.get("interaction_data")
    
    if error:
        msg = f"### System Error\nI encountered an error processing your request:\n\n`{error}`\n\nPlease ensure your configuration is correct."
        return {
            "messages": state.get("messages", []) + [AIMessage(content=msg)]
        }
        
    if intent == "GENERAL_ASSISTANCE":
        msg = (
            "### AI HCP Assistant\n"
            "Describe your HCP interaction naturally! I can automatically extract details, "
            "identify sentiment, suggest follow-ups, and save the interaction.\n\n"
            "**Examples:**\n"
            "- *'Met Dr. Rajesh today. Discussed CardioPlus, he was positive.'*\n"
            "- *'Search for cardiologist Rajesh'*\n"
            "- *'Change the sentiment to neutral'*\n"
            "- *'Summarize my last interaction'*"
        )
        return {
            "messages": state.get("messages", []) + [AIMessage(content=msg)]
        }
        
    if intent == "LOG_INTERACTION":
        if tool_result and tool_result.get("status") == "success" and not tool_result.get("confirmed"):
            msg = (
                f"### Interaction Logged successfully! 🎉\n"
                f"I have saved the interaction for **{tool_result['interaction']['hcp_name']}** (ID: {tool_result['interaction_id']}).\n\n"
                f"**Summary:** {tool_result['interaction']['ai_summary']}"
            )
            return {
                "messages": state.get("messages", []) + [AIMessage(content=msg)]
            }
        elif tool_result and tool_result.get("status") == "error":
            msg = f"### Failed to save interaction\n{tool_result.get('message')}"
            return {
                "messages": state.get("messages", []) + [AIMessage(content=msg)]
            }
            
        hcp_name = interaction_data.get("hcp_name") or "Not found (Please select)"
        int_type = interaction_data.get("interaction_type") or "Meeting"
        int_date = interaction_data.get("interaction_date") or "Today"
        int_time = interaction_data.get("interaction_time") or "Not specified"
        topics = interaction_data.get("topics_discussed") or "None"
        sentiment = interaction_data.get("sentiment") or "Neutral"
        materials = ", ".join(interaction_data.get("materials_shared") or []) or "None"
        
        samples_list = interaction_data.get("samples_distributed") or []
        samples = ", ".join([f"{s['name']} (qty: {s['quantity']})" for s in samples_list]) or "None"
        outcomes = interaction_data.get("outcomes") or "None"
        followups = interaction_data.get("follow_up_actions") or "None"
        
        msg = (
            f"### Extracted Interaction Details\n"
            f"I have extracted the following details from your description:\n\n"
            f"- **HCP Name**: {hcp_name}\n"
            f"- **Type**: {int_type}\n"
            f"- **Date**: {int_date}\n"
            f"- **Time**: {int_time}\n"
            f"- **Topics**: {topics}\n"
            f"- **Sentiment**: {sentiment}\n"
            f"- **Materials**: {materials}\n"
            f"- **Samples**: {samples}\n"
            f"- **Outcomes**: {outcomes}\n"
            f"- **Follow-up**: {followups}\n\n"
            f"Would you like me to log this interaction?"
        )
        return {
            "messages": state.get("messages", []) + [AIMessage(content=msg)]
        }

    if intent == "EDIT_INTERACTION":
        if tool_result and tool_result.get("status") == "success":
            updates_str = "\n".join([f"- **{field}**: {old} ➔ {new}" for field, (old, new) in zip(
                tool_result["old_values"].keys(),
                zip(tool_result["old_values"].values(), tool_result["updated_values"].values())
            )])
            msg = (
                f"### Interaction Updated! ✏\n"
                f"I updated the following fields for interaction **#{tool_result['interaction_id']}** ({tool_result['hcp_name']}):\n\n"
                f"{updates_str}"
            )
        elif tool_result and tool_result.get("status") == "noop":
            msg = f"### No changes made\nThe fields specified already have those values."
        else:
            msg = f"### Failed to edit interaction\n{tool_result.get('message') if tool_result else 'Unknown error'}"
            
        return {
            "messages": state.get("messages", []) + [AIMessage(content=msg)]
        }

    if intent == "SEARCH_HCP":
        hcps = tool_result.get("hcps", []) if tool_result else []
        if hcps:
            hcp_str = "\n".join([f"- **{h['name']}** ({h['specialty']} - {h['organization']}) [Code: {h['hcp_code']}]" for h in hcps])
            msg = f"### HCP Search Results 🔍\nI found the following matching professionals:\n\n{hcp_str}"
        else:
            msg = "### HCP Search Results 🔍\nNo matching Healthcare Professionals were found."
            
        return {
            "messages": state.get("messages", []) + [AIMessage(content=msg)]
        }

    if intent == "CREATE_FOLLOWUP":
        if tool_result and tool_result.get("status") == "success":
            f = tool_result["followup"]
            time_str = f" at {f['due_time']}" if f.get('due_time') else ""
            msg = (
                f"### Follow-up Task Scheduled! 📅\n"
                f"I scheduled a follow-up action for **{f['hcp_name']}**:\n\n"
                f"- **Task**: {f['description']}\n"
                f"- **Due Date**: {f['due_date']}{time_str}\n"
                f"- **Priority**: {f['priority']}"
            )
        else:
            msg = f"### Failed to schedule follow-up\n{tool_result.get('message') if tool_result else 'Unknown error'}"
            
        return {
            "messages": state.get("messages", []) + [AIMessage(content=msg)]
        }

    if intent == "SUMMARIZE_INTERACTION":
        if tool_result and tool_result.get("status") == "success":
            msg = (
                f"### Sales Interaction Summary (ID: #{tool_result['interaction_id']}) 📄\n"
                f"**HCP**: {tool_result['hcp_name']}\n\n"
                f"{tool_result['summary']}"
            )
        else:
            msg = f"### Failed to summarize interaction\n{tool_result.get('message') if tool_result else 'Unknown error'}"
            
        return {
            "messages": state.get("messages", []) + [AIMessage(content=msg)]
        }

    return {
        "messages": state.get("messages", []) + [AIMessage(content="I processed your request, but wasn't sure how to present it.")]
    }

# Build LangGraph StateGraph
builder = StateGraph(AgentState)

# Add Nodes
builder.add_node("analyze_intent", analyze_intent_node)
builder.add_node("extract_interaction", extract_interaction_node)
builder.add_node("execute_tool", execute_tool_node)
builder.add_node("generate_response", generate_response_node)

# Set Entry Point
builder.set_entry_point("analyze_intent")

# Add Edges
builder.add_edge("analyze_intent", "extract_interaction")

# Add Conditional Edges
builder.add_conditional_edges(
    "extract_interaction",
    route_tool_edge,
    {
        "execute_tool": "execute_tool",
        "generate_response": "generate_response"
    }
)

builder.add_edge("execute_tool", "generate_response")
builder.add_edge("generate_response", END)

# Compile Graph
memory = MemorySaver()
graph = builder.compile(checkpointer=memory)
