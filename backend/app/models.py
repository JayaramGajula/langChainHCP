from datetime import datetime
from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, Date, Time
from sqlalchemy.orm import relationship
from .db import Base


class HCP(Base):
    __tablename__ = "hcps"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(120), nullable=False, index=True)
    specialty = Column(String(120))
    organization = Column(String(180))
    interactions = relationship("Interaction", back_populates="hcp", cascade="all, delete")


class Interaction(Base):
    __tablename__ = "interactions"
    id = Column(Integer, primary_key=True, index=True)
    hcp_id = Column(Integer, ForeignKey("hcps.id"), nullable=False)
    type = Column(String(40), default="Meeting")
    date = Column(Date)
    time = Column(Time)
    attendees = Column(Text, default="")
    topics = Column(Text, default="")
    materials = Column(Text, default="")
    samples = Column(Text, default="")
    sentiment = Column(String(20), default="Neutral")
    outcomes = Column(Text, default="")
    follow_ups = Column(Text, default="")
    created_at = Column(DateTime, default=datetime.utcnow)

    hcp = relationship("HCP", back_populates="interactions")
