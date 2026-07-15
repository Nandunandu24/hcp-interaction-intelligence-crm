from datetime import date, datetime, time
from typing import List, Dict, Any, Optional
from langchain_core.tools import tool
from app.database import SessionLocal
from app.models.interaction import Interaction as InteractionModel
from app.models.hcp import HCP as HCPModel
from app.tools.summarize_interaction import summarize_interaction

@tool
def log_interaction(
    hcp_id: int,
    interaction_type: str = "Meeting",
    interaction_date: str = "",
    interaction_time: Optional[str] = None,
    attendees: List[str] = [],
    topics_discussed: str = "",
    materials_shared: List[str] = [],
    samples_distributed: List[Dict[str, Any]] = [],
    sentiment: str = "Neutral",
    outcomes: str = "",
    follow_up_actions: str = "",
    ai_summary: Optional[str] = None
) -> Dict[str, Any]:
    """
    Create and save a new HCP interaction.
    """
    if not hcp_id:
        return {"status": "error", "message": "Missing HCP ID"}
    
    db = SessionLocal()
    try:
        # Validate HCP
        hcp = db.query(HCPModel).filter(HCPModel.id == int(hcp_id)).first()
        if not hcp:
            return {"status": "error", "message": f"HCP with ID {hcp_id} not found."}
        
        # Parse date
        if interaction_date:
            try:
                parsed_date = datetime.strptime(interaction_date, "%Y-%m-%d").date()
            except ValueError:
                parsed_date = date.today()
        else:
            parsed_date = date.today()
            
        # Parse time
        parsed_time = None
        if interaction_time and interaction_time.strip():
            try:
                parts = interaction_time.split(":")
                if len(parts) >= 2:
                    parsed_time = time(int(parts[0]), int(parts[1]))
            except ValueError:
                pass
        # Normalize sentiment
        if sentiment:
            sentiment = sentiment.capitalize()
            if sentiment not in ["Positive", "Neutral", "Negative"]:
                sentiment = "Neutral"
        else:
            sentiment = "Neutral"
            
        # Format samples distributed
        normalized_samples = []
        for sample in samples_distributed:
            if isinstance(sample, dict):
                name = sample.get("name")
                qty = sample.get("quantity")
                try:
                    qty = int(qty) if qty is not None else 0
                except (ValueError, TypeError):
                    qty = 0
                if name:
                    normalized_samples.append({"name": name, "quantity": qty})

        # Generate summary using summarize_interaction tool if not present
        if not ai_summary:
            try:
                ai_summary = summarize_interaction.invoke({
                    "hcp_name": hcp.name,
                    "interaction_type": interaction_type,
                    "topics_discussed": topics_discussed,
                    "sentiment": sentiment,
                    "materials_shared": materials_shared,
                    "samples_distributed": normalized_samples,
                    "outcomes": outcomes,
                    "follow_up_actions": follow_up_actions
                })
            except Exception as e:
                ai_summary = f"Summary generation failed: {str(e)}"
        
        # Save to DB
        db_interaction = InteractionModel(
            hcp_id=hcp.id,
            interaction_type=interaction_type,
            interaction_date=parsed_date,
            interaction_time=parsed_time,
            attendees=attendees,
            topics_discussed=topics_discussed,
            materials_shared=materials_shared,
            samples_distributed=normalized_samples,
            sentiment=sentiment,
            outcomes=outcomes,
            follow_up_actions=follow_up_actions,
            ai_summary=ai_summary
        )
        
        db.add(db_interaction)
        db.commit()
        db.refresh(db_interaction)
        
        return {
            "status": "success",
            "message": f"Interaction logged successfully for {hcp.name}.",
            "interaction_id": db_interaction.id,
            "interaction": {
                "id": db_interaction.id,
                "hcp_id": db_interaction.hcp_id,
                "hcp_name": hcp.name,
                "interaction_type": db_interaction.interaction_type,
                "interaction_date": str(db_interaction.interaction_date),
                "interaction_time": str(db_interaction.interaction_time) if db_interaction.interaction_time else None,
                "topics_discussed": db_interaction.topics_discussed,
                "sentiment": db_interaction.sentiment,
                "materials_shared": db_interaction.materials_shared,
                "samples_distributed": db_interaction.samples_distributed,
                "follow_up_actions": db_interaction.follow_up_actions,
                "ai_summary": db_interaction.ai_summary
            }
        }
    except Exception as e:
        db.rollback()
        return {"status": "error", "message": f"Database error during log: {str(e)}"}
    finally:
        db.close()
