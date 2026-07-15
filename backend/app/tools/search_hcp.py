from langchain_core.tools import tool
from app.database import SessionLocal
from app.services.search_service import search_hcps_hybrid

@tool
def search_hcp(query: str) -> list:
    """
    Search healthcare professionals by name, code, or specialty using hybrid search.
    """
    if not query or query.strip() == "":
        return []
    
    db = SessionLocal()
    try:
        results = search_hcps_hybrid(query, db)
        
        return [
            {
                "id": hcp.id,
                "hcp_code": hcp.hcp_code,
                "name": hcp.name,
                "specialty": hcp.specialty,
                "organization": hcp.organization
            }
            for hcp in results
        ]
    finally:
        db.close()
