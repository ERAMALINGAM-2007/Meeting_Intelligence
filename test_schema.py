from schemas.meeting import (
    MeetingAnalysis,
    Decision,
    ActionItem
)


analysis = MeetingAnalysis(
    meeting_title="Weekly Project Meeting",
    summary="The team discussed the authentication module.",
    key_points=[
        "Authentication API is incomplete.",
        "Testing will happen after implementation."
    ],
    decisions=[
        Decision(
            decision="Use PostgreSQL",
            context="The team selected PostgreSQL as the project database."
        )
    ],
    action_items=[
        ActionItem(
            task="Complete authentication API",
            owner="Rahul",
            deadline="Friday",
            priority="High",
            status="Pending",
            confidence=0.95
        )
    ]
)


print(analysis.model_dump_json(indent=2))