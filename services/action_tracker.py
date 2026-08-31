from typing import Optional, List, Dict, Any
from database.db import DatabaseManager
from utils.date_utils import get_deadline_status, parse_flexible_date
from config import DB_PATH


class ActionTracker:

    def __init__(self, db_path: str = DB_PATH):
        self.db = DatabaseManager(db_path=db_path)

    # ========================================================
    # MEETINGS
    # ========================================================

    def add_meeting(
        self,
        title: str,
        summary: str,
        transcript: str,
        meeting_date: Optional[str] = None,
        speaker_transcript: Optional[List[Dict[str, Any]]] = None,
        audio_path: Optional[str] = None,
        duration_seconds: Optional[float] = None,
        participants: Optional[List[str]] = None,
        key_points: Optional[List[str]] = None,
        decisions: Optional[List[Dict[str, Any]]] = None,
        action_items: Optional[List[Dict[str, Any]]] = None,
        speaker_mappings: Optional[Dict[str, str]] = None
    ) -> int:
        return self.db.save_full_meeting(
            title=title,
            meeting_date=meeting_date,
            summary=summary,
            transcript=transcript,
            speaker_transcript=speaker_transcript,
            audio_path=audio_path,
            duration_seconds=duration_seconds,
            participants=participants,
            key_points=key_points,
            decisions=decisions,
            action_items=action_items,
            speaker_mappings=speaker_mappings
        )

    def get_meetings(self) -> List[Dict[str, Any]]:
        return self.db.get_meetings()

    def get_meeting(self, meeting_id: int) -> Optional[Dict[str, Any]]:
        return self.db.get_meeting_details(meeting_id)

    def delete_meeting(self, meeting_id: int):
        self.db.delete_meeting(meeting_id)

    def clear_all_meetings_and_actions(self):
        self.db.clear_all_data()

    def update_speaker_mapping(self, meeting_id: int, speaker_id: str, new_name: str):
        self.db.update_speaker_mapping(meeting_id, speaker_id, new_name)

    # ========================================================
    # ACTION ITEMS
    # ========================================================

    def add_action(
        self,
        meeting_title: Optional[str],
        task: str,
        owner: Optional[str] = None,
        deadline: Optional[str] = None,
        priority: str = "Medium",
        status: str = "Pending",
        confidence: float = 1.0,
        evidence: Optional[str] = None,
        meeting_id: Optional[int] = None
    ) -> int:
        return self.db.add_action_item(
            task=task,
            meeting_id=meeting_id,
            meeting_title=meeting_title,
            owner=owner,
            deadline=deadline,
            priority=priority,
            status=status,
            confidence=confidence,
            evidence=evidence
        )

    def get_actions(
        self,
        status: Optional[str] = None,
        owner: Optional[str] = None,
        priority: Optional[str] = None,
        meeting_id: Optional[int] = None,
        search_query: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        return self.db.get_action_items(
            status=status,
            owner=owner,
            priority=priority,
            meeting_id=meeting_id,
            search_query=search_query
        )

    def update_status(self, action_id: int, status: str):
        self.db.update_action_status(action_id, status)

    def update_action(
        self,
        action_id: int,
        task: str,
        owner: Optional[str],
        deadline: Optional[str],
        priority: str,
        status: str
    ):
        self.db.update_action_item(
            action_id=action_id,
            task=task,
            owner=owner,
            deadline=deadline,
            priority=priority,
            status=status
        )

    def delete_action(self, action_id: int):
        self.db.delete_action_item(action_id)

    def get_owners(self) -> List[str]:
        return self.db.get_all_owners()

    # ========================================================
    # METRICS & DEADLINE EVALUATION
    # ========================================================

    @staticmethod
    def deadline_status(deadline: Optional[str], status: str) -> str:
        return get_deadline_status(deadline, status)

    def get_metrics(self) -> Dict[str, Any]:
        actions = self.get_actions()
        meetings = self.get_meetings()

        total_actions = len(actions)
        pending = sum(1 for a in actions if a["status"] == "Pending")
        in_progress = sum(1 for a in actions if a["status"] == "In Progress")
        completed = sum(1 for a in actions if a["status"] == "Completed")
        overdue = sum(
            1 for a in actions
            if self.deadline_status(a.get("deadline"), a.get("status")) == "Overdue"
        )
        due_today = sum(
            1 for a in actions
            if self.deadline_status(a.get("deadline"), a.get("status")) == "Due today"
        )
        completion_rate = (completed / total_actions * 100) if total_actions > 0 else 0.0

        return {
            "total_meetings": len(meetings),
            "total_actions": total_actions,
            "pending": pending,
            "in_progress": in_progress,
            "completed": completed,
            "overdue": overdue,
            "due_today": due_today,
            "completion_rate": completion_rate
        }