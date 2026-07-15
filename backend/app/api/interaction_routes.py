from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from app.database import get_db
from app.models.interaction import Interaction as InteractionModel
from app.models.hcp import HCP as HCPModel
from app.schemas.interaction import Interaction, InteractionCreate, InteractionUpdate
from app.tools.summarize_interaction import summarize_interaction

router = APIRouter(prefix="/api/interactions", tags=["Interactions"])

@router.get("", response_model=List[Interaction])
def list_interactions(db: Session = Depends(get_db)):
    """List all interactions, ordered by date and time descending."""
    return db.query(InteractionModel).order_by(
        InteractionModel.interaction_date.desc(),
        InteractionModel.interaction_time.desc()
    ).all()

@router.get("/{interaction_id}", response_model=Interaction)
def get_interaction(interaction_id: int, db: Session = Depends(get_db)):
    """Get interaction by ID."""
    db_interaction = db.query(InteractionModel).filter(InteractionModel.id == interaction_id).first()
    if not db_interaction:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Interaction with ID {interaction_id} not found"
        )
    return db_interaction

@router.post("", response_model=Interaction, status_code=status.HTTP_201_CREATED)
def create_interaction(interaction: InteractionCreate, db: Session = Depends(get_db)):
    """Log a new HCP interaction manually."""
    # Verify HCP exists
    hcp = db.query(HCPModel).filter(HCPModel.id == interaction.hcp_id).first()
    if not hcp:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"HCP with ID {interaction.hcp_id} not found"
        )
    
    # Check if we should generate an AI summary
    ai_summary = interaction.ai_summary
    if not ai_summary:
        try:
            summary_data = {
                "hcp_name": hcp.name,
                "interaction_type": interaction.interaction_type,
                "topics_discussed": interaction.topics_discussed or "",
                "materials_shared": interaction.materials_shared or [],
                "samples_distributed": [s.model_dump() for s in (interaction.samples_distributed or [])],
                "sentiment": interaction.sentiment or "Neutral",
                "outcomes": interaction.outcomes or "",
                "follow_up_actions": interaction.follow_up_actions or ""
            }
            ai_summary = summarize_interaction.invoke(summary_data)
        except Exception:
            ai_summary = "Interaction logged manually."

    # Convert schemas to JSON formats for SQLAlchemy
    samples_list = [s.model_dump() for s in (interaction.samples_distributed or [])]
    
    db_interaction = InteractionModel(
        hcp_id=interaction.hcp_id,
        interaction_type=interaction.interaction_type,
        interaction_date=interaction.interaction_date,
        interaction_time=interaction.interaction_time,
        attendees=interaction.attendees,
        topics_discussed=interaction.topics_discussed,
        materials_shared=interaction.materials_shared,
        samples_distributed=samples_list,
        sentiment=interaction.sentiment,
        outcomes=interaction.outcomes,
        follow_up_actions=interaction.follow_up_actions,
        ai_summary=ai_summary
    )
    
    db.add(db_interaction)
    db.commit()
    db.refresh(db_interaction)
    return db_interaction

@router.put("/{interaction_id}", response_model=Interaction)
def update_interaction(interaction_id: int, updates: InteractionUpdate, db: Session = Depends(get_db)):
    """Update fields of an existing interaction."""
    db_interaction = db.query(InteractionModel).filter(InteractionModel.id == interaction_id).first()
    if not db_interaction:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Interaction with ID {interaction_id} not found"
        )
        
    update_data = updates.model_dump(exclude_unset=True)
    
    # Handle custom mapping for samples distributed list of objects
    if "samples_distributed" in update_data and update_data["samples_distributed"] is not None:
        update_data["samples_distributed"] = [s.model_dump() if hasattr(s, "model_dump") else s for s in update_data["samples_distributed"]]
        
    for field, value in update_data.items():
        setattr(db_interaction, field, value)
        
    db.commit()
    db.refresh(db_interaction)
    return db_interaction
