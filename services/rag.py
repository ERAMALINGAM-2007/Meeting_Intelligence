from typing import Optional, List, Dict, Any
from services.llm import LLMService
from services.action_tracker import ActionTracker


class MeetingQAService:

    def __init__(self, model_name: Optional[str] = None):
        self.llm = LLMService(model_name=model_name) if model_name else LLMService()
        self.tracker = ActionTracker()

    def ask(
        self,
        question: str,
        active_meeting_context: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        Answers a user query using the active meeting context or all historical meetings in the database.
        """
        if not question or not question.strip():
            return "Please enter a valid question."

        context_blocks = []

        # 1. Active meeting if provided
        if active_meeting_context:
            title = active_meeting_context.get("analysis", {}).meeting_title if hasattr(active_meeting_context.get("analysis"), "meeting_title") else active_meeting_context.get("title", "Current Meeting")
            summary = active_meeting_context.get("analysis", {}).summary if hasattr(active_meeting_context.get("analysis"), "summary") else active_meeting_context.get("summary", "")
            transcript = active_meeting_context.get("transcript", "")
            context_blocks.append(f"--- CURRENT ACTIVE MEETING: {title} ---\nSummary: {summary}\nTranscript:\n{transcript[:4000]}")

        # 2. Historical meetings
        meetings = self.tracker.get_meetings()
        actions = self.tracker.get_actions()

        if meetings:
            context_blocks.append("--- HISTORICAL MEETINGS REPOSITORY ---")
            for m in meetings[:5]:  # Top 5 most recent
                m_details = self.tracker.get_meeting(m["id"])
                if m_details:
                    context_blocks.append(
                        f"Meeting #{m['id']} ({m['title']}, Date: {m.get('meeting_date', 'N/A')}):\n"
                        f"Summary: {m_details.get('summary', '')}\n"
                        f"Decisions: {', '.join(d['decision'] for d in m_details.get('decisions', []))}\n"
                    )

        if actions:
            context_blocks.append("--- TRACKED ACTION ITEMS ---")
            for a in actions[:15]:
                context_blocks.append(
                    f"- Task: {a['task']} | Owner: {a.get('owner') or 'Unassigned'} | "
                    f"Deadline: {a.get('deadline') or 'None'} | Status: {a.get('status')} | Meeting: {a.get('meeting_title')}"
                )

        combined_context = "\n\n".join(context_blocks)

        prompt = f"""
You are a helpful AI Meeting Assistant for the 'Meeting Intelligence & Project Action Tracker' system.
Answer the user's question accurately using ONLY the meeting context provided below.

If the answer cannot be found in the context, say "I don't find that specific information in the recorded meetings."

==================================================
MEETING CONTEXT:
==================================================
{combined_context}

==================================================
USER QUESTION:
==================================================
{question}

Answer concisely and clearly:
"""
        return self.llm.generate(prompt, json_mode=False)
