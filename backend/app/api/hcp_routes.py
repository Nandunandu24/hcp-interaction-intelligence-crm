from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from typing import List
from app.database import get_db
from app.schemas.hcp import HCP
from app.services.search_service import search_hcps_hybrid

router = APIRouter(prefix="/api/hcps", tags=["HCPs"])

@router.get("", response_model=List[HCP])
def list_hcps(db: Session = Depends(get_db)):
    """List all HCPs in the system."""
    from app.models.hcp import HCP as HCPModel
    return db.query(HCPModel).order_by(HCPModel.name).all()

@router.get("/search", response_model=List[HCP])
def search_hcps(query: str = Query(..., min_length=1), db: Session = Depends(get_db)):
    """Search HCPs by name, code, or specialty using hybrid search."""
    return search_hcps_hybrid(query, db)
