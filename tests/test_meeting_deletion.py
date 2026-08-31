import sqlite3

from services.action_tracker import ActionTracker


def test_delete_meeting_removes_related_records_and_audio(tmp_path):
    audio_path = tmp_path / "meeting.wav"
    audio_path.write_bytes(b"audio")
    tracker = ActionTracker(db_path=str(tmp_path / "meetings.db"))

    meeting_id = tracker.add_meeting(
        title="Planning Meeting",
        summary="Plan the next release.",
        transcript="We will ship next week.",
        audio_path=str(audio_path),
        participants=["Alex"],
        key_points=["Ship next week"],
        decisions=[{"decision": "Ship next week", "context": "Ready for release"}],
        action_items=[{"task": "Prepare release notes", "owner": "Alex"}],
        speaker_mappings={"SPEAKER_00": "Alex"},
    )

    tracker.delete_meeting(meeting_id)

    assert tracker.get_meeting(meeting_id) is None
    assert tracker.get_actions(meeting_id=meeting_id) == []
    assert not audio_path.exists()

    with sqlite3.connect(tmp_path / "meetings.db") as connection:
        for table in (
            "meeting_participants",
            "meeting_key_points",
            "decisions",
            "speaker_mappings",
        ):
            assert connection.execute(
                f"SELECT COUNT(*) FROM {table} WHERE meeting_id = ?", (meeting_id,)
            ).fetchone()[0] == 0