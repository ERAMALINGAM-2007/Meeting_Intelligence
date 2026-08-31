import os
import sys
from pathlib import Path

# Add project root to sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from schemas.meeting import MeetingAnalysis, Decision, ActionItem
from services.action_tracker import ActionTracker
from services.export import MeetingExportService
from services.rag import MeetingQAService


def test_system():
    print("Testing Database & Action Tracker...")
    tracker = ActionTracker(db_path="meeting_intelligence.db")

    # Add mock meeting
    m_id = tracker.add_meeting(
        title="Weekly Engineering Sync",
        meeting_date="2026-08-25",
        summary="Engineering team reviewed API progress and database migration.",
        transcript="Rahul: We need to complete the auth API.\nPriya: I will finish it by Friday.",
        participants=["Rahul", "Priya"],
        key_points=["Auth API is in progress", "PostgreSQL migration scheduled"],
        decisions=[{"decision": "Use PostgreSQL for database", "context": "Better transaction isolation"}],
        action_items=[
            {
                "task": "Complete the authentication API",
                "owner": "Priya",
                "deadline": "2026-08-28",
                "priority": "High",
                "status": "Pending",
                "confidence": 0.95,
                "evidence": "Priya: I will finish it by Friday."
            }
        ],
        speaker_mappings={"SPEAKER_00": "Rahul", "SPEAKER_01": "Priya"}
    )
    print(f"[OK] Saved meeting #{m_id}")

    # Fetch meeting
    meeting = tracker.get_meeting(m_id)
    assert meeting is not None, "Meeting not found"
    assert meeting["title"] == "Weekly Engineering Sync"
    assert len(meeting["action_items"]) == 1
    assert len(meeting["decisions"]) == 1
    print(f"[OK] Verified meeting details: {meeting['title']}, Actions: {len(meeting['action_items'])}")

    # Update Action Status
    act_id = meeting["action_items"][0]["id"]
    tracker.update_status(act_id, "In Progress")
    updated_actions = tracker.get_actions(meeting_id=m_id)
    assert updated_actions[0]["status"] == "In Progress"
    print("[OK] Verified action status update to 'In Progress'")

    # Test Metrics
    metrics = tracker.get_metrics()
    print(f"[OK] Metrics: Total Actions: {metrics['total_actions']}, In Progress: {metrics['in_progress']}")

    # Test Export Service
    print("\nTesting Export Service...")
    exporter = MeetingExportService()
    analysis = MeetingAnalysis(
        meeting_title="Weekly Engineering Sync",
        meeting_date="2026-08-25",
        summary="Engineering team reviewed API progress.",
        participants=["Rahul", "Priya"],
        key_points=["Auth API is in progress"],
        decisions=[Decision(decision="Use PostgreSQL", context="Better transactions")],
        action_items=[ActionItem(task="Complete auth API", owner="Priya", deadline="Friday")]
    )

    pdf_out = "data/exports/test_report.pdf"
    exporter.generate_pdf(analysis, "Rahul: Hello\nPriya: Hi", pdf_out)
    assert os.path.exists(pdf_out), "PDF not generated"
    print(f"[OK] Generated PDF report: {pdf_out}")

    md_out = exporter.generate_markdown(analysis, "Rahul: Hello\nPriya: Hi")
    assert "Weekly Engineering Sync" in md_out
    print("[OK] Generated Markdown minutes")

    json_out = exporter.generate_json(analysis, "Rahul: Hello\nPriya: Hi")
    assert "Weekly Engineering Sync" in json_out
    print("[OK] Generated JSON payload")

    print("\nALL SYSTEM TESTS PASSED SUCCESSFULLY! [OK]")


if __name__ == "__main__":
    test_system()
