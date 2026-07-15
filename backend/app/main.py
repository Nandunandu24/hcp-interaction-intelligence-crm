import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.config import settings
from app.database import engine, Base, SessionLocal
from app.models.hcp import HCP as HCPModel
from app.api.hcp_routes import router as hcp_router
from app.api.interaction_routes import router as interaction_router
from app.api.followup_routes import router as followup_router
from app.api.agent_routes import router as agent_router

# Initialize database tables
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="AI-First CRM - HCP Interaction Intelligence",
    description="A FastAPI backend with LangGraph agent workflow for HCP interaction management.",
    version="1.0.0"
)

# CORS configuration
origins = [
    settings.FRONTEND_URL,
    "http://localhost:5173",
    "http://localhost:3000",
    "*"
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register routers
app.include_router(hcp_router)
app.include_router(interaction_router)
app.include_router(followup_router)
app.include_router(agent_router)

@app.get("/health")
def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "database": "connected",
        "groq_configured": bool(settings.GROQ_API_KEY)
    }

# Database seeding logic
@app.on_event("startup")
def seed_database():
    db = SessionLocal()
    try:
        # Check if HCPs are already seeded
        hcp_count = db.query(HCPModel).count()
        if hcp_count == 0:
            print("Seeding database with default HCPs...")
            default_hcps = [
                HCPModel(hcp_code="HCP001", name="Dr. Rajesh Kumar", specialty="Cardiology", organization="Metro Cardio Hospital"),
                HCPModel(hcp_code="HCP002", name="Dr. Priya Sharma", specialty="Endocrinology", organization="Apex Diabetes Clinic"),
                HCPModel(hcp_code="HCP003", name="Dr. Meera Rao", specialty="General Medicine", organization="City Health Care"),
                HCPModel(hcp_code="HCP004", name="Dr. Arjun Patel", specialty="Diabetology", organization="Patel Endocrine Center"),
            ]
            db.add_all(default_hcps)
            db.commit()
            print("Seeding complete!")
        else:
            print(f"Database already contains {hcp_count} HCPs. Skipping seeding.")
    except Exception as e:
        print(f"Error during seeding: {e}")
        db.rollback()
    finally:
        db.close()

if __name__ == "__main__":
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
