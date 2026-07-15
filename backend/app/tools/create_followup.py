import re
from datetime import date, timedelta, datetime
from typing import Optional, Dict, Any
from langchain_core.tools import tool
from app.database import SessionLocal
from app.models.followup import FollowUp as FollowUpModel
from app.models.interaction import Interaction as InteractionModel
from app.models.hcp import HCP as HCPModel

def parse_relative_date(date_str: str) -> date:
    """
    Parse relative date strings into a datetime.date object.
    Supports: 'tomorrow', 'next week', 'two weeks', '2 weeks', 'in 3 days', etc.
    Uses the system date at runtime.
    """
    today = date.today()
    if not date_str:
        return today + timedelta(days=7) # Default to next week
        
    ds = date_str.lower().strip()
    
    # Check for "in X days" or "X days"
    match_days = re.search(r"(?:in\s+)?(\d+)\s+days?", ds)
    if match_days:
        num_days = int(match_days.group(1))
        return today + timedelta(days=num_days)
        
    # Check for "in X weeks" or "X weeks"
    match_weeks = re.search(r"(?:in\s+)?(\d+)\s+weeks?", ds)
    if match_weeks:
        num_weeks = int(match_weeks.group(1))
        return today + timedelta(days=num_weeks * 7)

    if "tomorrow" in ds:
        return today + timedelta(days=1)
    elif "next week" in ds or "in a week" in ds or "1 week" in ds:
        return today + timedelta(days=7)
    elif "two weeks" in ds or "2 weeks" in ds or "in two weeks" in ds or "in 2 weeks" in ds:
        return today + timedelta(days=14)
    elif "three weeks" in ds or "3 weeks" in ds:
        return today + timedelta(days=21)
    elif "month" in ds or "in a month" in ds or "4 weeks" in ds:
        return today + timedelta(days=30)
    
    # Try parsing direct ISO date or other common formats
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%m/%d/%Y"):
        try:
            return datetime.strptime(ds, fmt).date()
        except ValueError:
            pass
            
    return today + timedelta(days=7) # Default fallback

@tool
def create_followup(
    description: str,
    hcp_id: Optional[int] = None,
    interaction_id: Optional[int] = None,
    due_date: Optional[str] = None,
    due_time: Optional[str] = None,
    relative_date: Optional[str] = None,
    priority: str = "Medium",
    status: str = "Pending"
) -> Dict[str, Any]:
    """
    Create a follow-up action related to an HCP interaction.
    """
    if not description:
        return {"status": "error", "message": "Missing follow-up description"}
        
    db = SessionLocal()
    try:
        # If no interaction_id is provided, find the most recent interaction
        if not interaction_id:
            db_interaction = db.query(InteractionModel).order_by(InteractionModel.id.desc()).first()
            if db_interaction:
                interaction_id = db_interaction.id
                if not hcp_id:
                    hcp_id = db_interaction.hcp_id
        else:
            db_interaction = db.query(InteractionModel).filter(InteractionModel.id == int(interaction_id)).first()
            if db_interaction and not hcp_id:
                hcp_id = db_interaction.hcp_id
                
        # If still no hcp_id, query the first HCP generally
        if not hcp_id:
            db_hcp = db.query(HCPModel).first()
            if not db_hcp:
                return {"status": "error", "message": "No HCPs available to assign follow-up to."}
            hcp_id = db_hcp.id
            
        # Verify HCP exists
        hcp = db.query(HCPModel).filter(HCPModel.id == int(hcp_id)).first()
        if not hcp:
            return {"status": "error", "message": f"HCP with ID {hcp_id} not found."}
            
        # Resolve due date
        due_date_input = due_date or relative_date
        resolved_date = parse_relative_date(due_date_input)
        
        # Parse due_time
        parsed_time = None
        if due_time and due_time.strip():
            try:
                from datetime import time as time_type
                parts = due_time.split(":")
                if len(parts) >= 2:
                    parsed_time = time_type(int(parts[0]), int(parts[1]))
            except ValueError:
                pass
        
        # Create followup
        db_followup = FollowUpModel(
            interaction_id=interaction_id,
            hcp_id=hcp_id,
            description=description,
            due_date=resolved_date,
            due_time=parsed_time,
            priority=priority,
            status=status
        )
        
        db.add(db_followup)
        db.commit()
        db.refresh(db_followup)
        
        return {
            "status": "success",
            "message": f"Follow-up scheduled successfully for {hcp.name}.",
            "followup_id": db_followup.id,
            "followup": {
                "id": db_followup.id,
                "interaction_id": db_followup.interaction_id,
                "hcp_id": db_followup.hcp_id,
                "hcp_name": hcp.name,
                "description": db_followup.description,
                "due_date": str(db_followup.due_date),
                "due_time": str(db_followup.due_time) if db_followup.due_time else None,
                "priority": db_followup.priority,
                "status": db_followup.status
            }
        }
    except Exception as e:
        db.rollback()
        return {"status": "error", "message": f"Database error during follow-up creation: {str(e)}"}
    finally:
        db.close()
