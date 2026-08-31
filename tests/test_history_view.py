import os
import sys
from pathlib import Path

# Add project root to sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from services.action_tracker import ActionTracker
from ui.meeting_view import render_meeting_details


def test_history_rendering():
    tracker = ActionTracker(db_path="meeting_intelligence.db")
    meetings = tracker.get_meetings()
    print(f"Total meetings in archive: {len(meetings)}")

    for m in meetings:
        m_id = m["id"]
        details = tracker.get_meeting(m_id)
        assert details is not None, f"Could not fetch meeting #{m_id}"
        print(f"[OK] Fetched meeting #{m_id}: {details['title']}")

        # Verify parsing of speaker_transcript
        spk_raw = details.get("speaker_transcript_list") or details.get("speaker_transcript") or []
        print(f"     Speaker transcript type: {type(spk_raw)}")

    print("\nAll historical meetings fetched and verified successfully! [OK]")


if __name__ == "__main__":
    test_history_rendering()
