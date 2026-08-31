from typing import List, Optional
from pydantic import BaseModel, Field


class Decision(BaseModel):
    decision: str
    context: Optional[str] = None


class ActionItem(BaseModel):
    task: str
    owner: Optional[str] = None
    deadline: Optional[str] = None
    priority: str = Field(default="Medium")
    status: str = Field(default="Pending")
    confidence: float = Field(default=0.85, ge=0.0, le=1.0)
    evidence: Optional[str] = None


class MeetingAnalysis(BaseModel):
    meeting_title: str = Field(default="General Meeting")
    meeting_date: Optional[str] = None
    summary: str = Field(default="")
    participants: List[str] = Field(default_factory=list)
    key_points: List[str] = Field(default_factory=list)
    decisions: List[Decision] = Field(default_factory=list)
    action_items: List[ActionItem] = Field(default_factory=list)