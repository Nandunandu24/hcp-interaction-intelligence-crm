from typing import Dict, Any, Optional
from langchain_core.tools import tool
from app.database import SessionLocal
from app.models.interaction import Interaction as InteractionModel
from app.models.hcp import HCP as HCPModel

@tool
def edit_interaction(
    updates: Dict[str, Any],
    interaction_id: Optional[int] = None
) -> Dict[str, Any]:
    """
    Modify an existing interaction.
    """
    db = SessionLocal()
    try:
        # If no interaction_id is provided, find the most recent interaction
        if not interaction_id:
            db_interaction = db.query(InteractionModel).order_by(InteractionModel.id.desc()).first()
            if not db_interaction:
                return {"status": "error", "message": "No interactions found to edit."}
            interaction_id = db_interaction.id
        else:
            db_interaction = db.query(InteractionModel).filter(InteractionModel.id == int(interaction_id)).first()
            if not db_interaction:
                return {"status": "error", "message": f"Interaction with ID {interaction_id} not found."}
        
        # Get HCP name for context
        hcp = db.query(HCPModel).filter(HCPModel.id == db_interaction.hcp_id).first()
        hcp_name = hcp.name if hcp else "Unknown HCP"
        
        old_values = {}
        updated_values = {}
        
        valid_fields = [
            "interaction_type", "interaction_date", "interaction_time",
            "attendees", "topics_discussed", "materials_shared",
            "samples_distributed", "sentiment", "outcomes",
            "follow_up_actions", "ai_summary"
        ]
        
        for field, new_val in updates.items():
            if field in valid_fields:
                # Normalize sentiment capitalization
                if field == "sentiment" and isinstance(new_val, str):
                    new_val = new_val.capitalize()
                    if new_val not in ["Positive", "Neutral", "Negative"]:
                        new_val = "Neutral"
                        
                old_val = getattr(db_interaction, field)
                
                # Check if it actually changed
                if old_val != new_val:
                    old_values[field] = old_val
                    setattr(db_interaction, field, new_val)
                    updated_values[field] = new_val
                    
                    # Force SQLAlchemy to write updates for JSONB fields
                    if field in ["samples_distributed", "materials_shared", "attendees"]:
                        from sqlalchemy.orm.attributes import flag_modified
                        flag_modified(db_interaction, field)
        
        if updated_values:
            db.commit()
            db.refresh(db_interaction)
            return {
                "status": "success",
                "message": f"Interaction {interaction_id} updated successfully.",
                "interaction_id": interaction_id,
                "hcp_name": hcp_name,
                "old_values": old_values,
                "updated_values": updated_values,
                "interaction": {
                    "id": db_interaction.id,
                    "hcp_id": db_interaction.hcp_id,
                    "hcp_name": hcp_name,
                    "interaction_type": db_interaction.interaction_type,
                    "interaction_date": str(db_interaction.interaction_date),
                    "sentiment": db_interaction.sentiment,
                    "topics_discussed": db_interaction.topics_discussed,
                    "follow_up_actions": db_interaction.follow_up_actions,
                    "materials_shared": db_interaction.materials_shared,
                    "samples_distributed": db_interaction.samples_distributed
                }
            }
        else:
            return {
                "status": "noop",
                "message": "No fields were updated as the new values match the existing values.",
                "interaction_id": interaction_id
            }
            
    except Exception as e:
        db.rollback()
        return {"status": "error", "message": f"Database error during edit: {str(e)}"}
    finally:
        db.close()
