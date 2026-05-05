from datetime import date as date_t, time as time_t, datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict


class HCPOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    specialty: Optional[str] = None
    organization: Optional[str] = None


class InteractionBase(BaseModel):
    hcp_id: int
    type: str = "Meeting"
    date: Optional[date_t] = None
    time: Optional[time_t] = None
    attendees: str = ""
    topics: str = ""
    materials: str = ""
    samples: str = ""
    sentiment: str = "Neutral"
    outcomes: str = ""
    follow_ups: str = ""


class InteractionCreate(InteractionBase):
    pass


class InteractionUpdate(BaseModel):
    type: Optional[str] = None
    date: Optional[date_t] = None
    time: Optional[time_t] = None
    attendees: Optional[str] = None
    topics: Optional[str] = None
    materials: Optional[str] = None
    samples: Optional[str] = None
    sentiment: Optional[str] = None
    outcomes: Optional[str] = None
    follow_ups: Optional[str] = None


class InteractionOut(InteractionBase):
    model_config = ConfigDict(from_attributes=True)
    id: int
    created_at: datetime


class ChatRequest(BaseModel):
    message: str
    thread_id: Optional[str] = "default"


class ChatResponse(BaseModel):
    reply: str
    tool_calls: list[dict] = []
    extracted: Optional[dict] = None
    suggestions: Optional[list[str]] = None
