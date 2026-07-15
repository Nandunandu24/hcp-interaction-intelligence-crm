from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.followup import FollowUp as FollowUpModel
from app.models.hcp import HCP as HCPModel
from app.schemas.followup import FollowUp, FollowUpCreate

router = APIRouter(prefix="/api/followups", tags=["Followups"])

@router.post("", response_model=FollowUp, status_code=status.HTTP_201_CREATED)
def create_followup(followup: FollowUpCreate, db: Session = Depends(get_db)):
    """Create a new follow-up task manually."""
    # Verify HCP exists
    hcp = db.query(HCPModel).filter(HCPModel.id == followup.hcp_id).first()
    if not hcp:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"HCP with ID {followup.hcp_id} not found"
        )
        
    db_followup = FollowUpModel(
        interaction_id=followup.interaction_id,
        hcp_id=followup.hcp_id,
        description=followup.description,
        due_date=followup.due_date,
        due_time=followup.due_time,
        priority=followup.priority,
        status=followup.status
    )
    
    db.add(db_followup)
    db.commit()
    db.refresh(db_followup)
    return db_followup
