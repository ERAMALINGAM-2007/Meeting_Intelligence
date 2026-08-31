from typing import Optional, List
from datetime import datetime
from pydantic import BaseModel, Field


class SpeakerMappingRecord(BaseModel):
    id: Optional[int] = None
    meeting_id: int
    speaker_id: str
    assigned_name: str


class DecisionRecord(BaseModel):
    id: Optional[int] = None
    meeting_id: int
    decision: str
    context: Optional[str] = None


class ActionItemRecord(BaseModel):
    id: Optional[int] = None
    meeting_id: Optional[int] = None
    meeting_title: Optional[str] = None
    task: str
    owner: Optional[str] = None
    deadline: Optional[str] = None
    priority: str = "Medium"
    status: str = "Pending"
    confidence: float = 0.85
    evidence: Optional[str] = None
    created_at: Optional[str] = None
    updated_at: Optional[str] = None


class MeetingRecord(BaseModel):
    id: Optional[int] = None
    title: str
    meeting_date: Optional[str] = None
    summary: str = ""
    transcript: str = ""
    speaker_transcript: Optional[str] = None  # JSON string of attributed segments
    audio_path: Optional[str] = None
    duration_seconds: Optional[float] = None
    created_at: Optional[str] = None

    participants: List[str] = Field(default_factory=list)
    key_points: List[str] = Field(default_factory=list)
    decisions: List[DecisionRecord] = Field(default_factory=list)
    action_items: List[ActionItemRecord] = Field(default_factory=list)
    speaker_mappings: List[SpeakerMappingRecord] = Field(default_factory=list)
