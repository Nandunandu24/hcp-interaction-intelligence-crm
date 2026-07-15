from sqlalchemy import Column, Integer, String, DateTime
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from app.database import Base

class HCP(Base):
    __tablename__ = "hcps"

    id = Column(Integer, primary_key=True, index=True)
    hcp_code = Column(String, unique=True, index=True, nullable=False)
    name = Column(String, index=True, nullable=False)
    specialty = Column(String, nullable=True)
    organization = Column(String, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    interactions = relationship("Interaction", back_populates="hcp")
    followups = relationship("FollowUp", back_populates="hcp")
