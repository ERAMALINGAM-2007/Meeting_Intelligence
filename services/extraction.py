import json
import re
from typing import Optional, Dict, Any, List

from pydantic import ValidationError

from schemas.meeting import MeetingAnalysis, ActionItem, Decision
from services.llm import LLMService


class MeetingExtractionService:

    def __init__(self, model_name: Optional[str] = None):
        self.llm = LLMService(model_name=model_name) if model_name else LLMService()

    def analyze(self, transcript: str) -> MeetingAnalysis:
        if not transcript or not transcript.strip():
            raise ValueError("Transcript cannot be empty.")

        # Truncate very long transcripts to keep LLM fast on CPU
        transcript = LLMService.truncate_transcript(transcript)

        prompt = self._build_prompt(transcript)

        try:
            raw_response = self.llm.generate(prompt, json_mode=True)
            return self._parse_and_validate(raw_response)
        except Exception as first_error:
            print(f"Initial JSON extraction attempt failed ({first_error}). Retrying with structured schema prompt...")

            try:
                retry_prompt = self._build_retry_prompt(
                    transcript,
                    str(raw_response) if 'raw_response' in locals() else "",
                    str(first_error)
                )
                retry_response = self.llm.generate(retry_prompt, json_mode=True)
                return self._parse_and_validate(retry_response)
            except Exception as second_error:
                print(f"Retry extraction attempt also failed ({second_error}). Applying resilient heuristic fallback...")
                return self._fallback_extraction(transcript)

    def _build_prompt(self, transcript: str) -> str:
        return f"""
You are a strict meeting intelligence extraction system.

Analyze the meeting transcript below and extract structured intelligence strictly in JSON format.

==================================================
CRITICAL ANTI-HALLUCINATION RULES:
==================================================
1. FACTUAL ACCURACY: Use ONLY explicit facts stated in the transcript. Never invent, extrapolate, or guess information.
2. MEETING TITLE: Extract the explicit title if mentioned (e.g. "Committee of the Whole", "Sprint Planning"). If none is mentioned, output "General Meeting".
3. MEETING DATE: Extract explicit date mentioned (e.g. "March 10, 2026" -> "2026-03-10"). If not mentioned, return null.
4. PARTICIPANTS: Extract only individual human participants who spoke or were explicitly named as present. Do NOT list generic words (like "Someone", "Team", "All"), companies, departments, software tools, or organizations as participants.
5. KEY POINTS: Summarize the main topics discussed and factual updates as bullet points.
6. DECISIONS: Include only clear, explicit agreements, votes, or approved items (e.g., "approved", "agreed to use PostgreSQL", "passed unanimously"). Do NOT classify general discussions or debates without agreement as decisions. Provide brief context for each.
7. ACTION ITEMS: An action item is ONLY created when a specific individual or team explicitly commits to, is assigned, or requests a concrete forward-looking task (e.g., "I will complete the API by Friday", "Rahul, please review the PR").
   - Passive statements, suggestions ("Someone should probably..."), or general descriptions are NOT action items. If no explicit tasks were committed, return an empty array `[]`.
   - "task": Concise description of the action.
   - "owner": The explicit person assigned or taking responsibility (use speaker name/ID if they committed). If unassigned or unknown, return null.
   - "deadline": Explicit date or timeframe (e.g., "Friday", "2026-08-30"). If not stated, return null.
   - "priority": "High", "Medium", or "Low" (default to "Medium").
   - "status": Always "Pending".
   - "confidence": Float between 0.0 and 1.0 based on clarity of assignment.
   - "evidence": Direct quote or line from transcript proving the commitment.
8. If there are no decisions or no action items, return empty arrays `[]`.

==================================================
REQUIRED JSON STRUCTURE (OUTPUT ONLY RAW JSON):
==================================================
{{
    "meeting_title": "string",
    "meeting_date": "YYYY-MM-DD or null",
    "summary": "Executive summary of the meeting",
    "participants": ["Name 1", "Name 2"],
    "key_points": ["Point 1", "Point 2"],
    "decisions": [
        {{
            "decision": "Explicit decision made",
            "context": "Short context or rationale"
        }}
    ],
    "action_items": [
        {{
            "task": "Task description",
            "owner": "Person name or null",
            "deadline": "Deadline string or null",
            "priority": "Medium",
            "status": "Pending",
            "confidence": 0.95,
            "evidence": "Direct quote from transcript"
        }}
    ]
}}

==================================================
TRANSCRIPT TO ANALYZE:
==================================================
{transcript}
"""

    def _build_retry_prompt(
        self,
        transcript: str,
        previous_response: str,
        error: str
    ) -> str:
        return f"""
Output ONLY a valid JSON object matching the required schema with NO additional text before or after:

{{
    "meeting_title": "General Meeting",
    "meeting_date": null,
    "summary": "Executive summary of the meeting",
    "participants": [],
    "key_points": [],
    "decisions": [],
    "action_items": []
}}

Transcript to analyze:
{transcript}
"""

    def _parse_and_validate(self, raw_response: str) -> MeetingAnalysis:
        cleaned = self._clean_response(raw_response)
        data = json.loads(cleaned)
        data = self._normalize_data(data)
        return MeetingAnalysis.model_validate(data)

    def _clean_response(self, response: str) -> str:
        if not response or not response.strip():
            return "{}"

        cleaned = response.strip()

        # Remove markdown code block syntax if present
        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned, flags=re.IGNORECASE)
        cleaned = re.sub(r"\s*```$", "", cleaned)
        cleaned = cleaned.strip()

        # Extract the outermost JSON object
        first_brace = cleaned.find("{")
        last_brace = cleaned.rfind("}")

        if first_brace == -1:
            # No opening brace found - fallback empty json
            return "{}"

        if last_brace == -1 or last_brace <= first_brace:
            # Incomplete JSON - attempt auto-closure
            cleaned = cleaned[first_brace:] + "}"
        else:
            cleaned = cleaned[first_brace:last_brace + 1]

        # Fix trailing commas before closing braces/brackets
        cleaned = re.sub(r",\s*([\]}])", r"\1", cleaned)

        return cleaned

    def _fallback_extraction(self, transcript: str) -> MeetingAnalysis:
        """Resilient fallback extractor in the rare case LLM JSON output fails twice."""
        lines = [line.strip() for line in transcript.splitlines() if line.strip()]
        first_line = lines[0] if lines else ""

        # Extract basic participants from lines with "Name:" or "SPEAKER_XX:"
        participants = []
        for line in lines:
            if ":" in line:
                speaker_part = line.split(":", 1)[0].strip()
                if speaker_part and speaker_part not in participants and len(speaker_part) < 40:
                    if not any(spk in speaker_part.lower() for spk in ["speaker_0", "speaker_1", "speaker_2", "unknown"]):
                        participants.append(speaker_part)

        summary_text = f"Meeting transcript containing {len(lines)} discussion turns."
        if len(lines) > 2:
            summary_text = f"{lines[0]} ... {lines[min(4, len(lines)-1)]}"

        return MeetingAnalysis(
            meeting_title="General Meeting",
            meeting_date=None,
            summary=summary_text,
            participants=participants,
            key_points=[line[:120] for line in lines[:5]],
            decisions=[],
            action_items=[]
        )

    def _normalize_data(self, data: Dict[str, Any]) -> Dict[str, Any]:
        if not isinstance(data, dict):
            return {
                "meeting_title": "General Meeting",
                "meeting_date": None,
                "summary": "Meeting transcript processed.",
                "participants": [],
                "key_points": [],
                "decisions": [],
                "action_items": []
            }

        # 1. Meeting Title
        title = data.get("meeting_title")
        if not title or not isinstance(title, str) or title.strip().lower() in {"null", "none", ""}:
            data["meeting_title"] = "General Meeting"
        else:
            data["meeting_title"] = title.strip()

        # 2. Meeting Date
        mdate = data.get("meeting_date")
        if isinstance(mdate, str) and mdate.strip().lower() in {"null", "none", "unknown", "n/a", ""}:
            data["meeting_date"] = None

        # 3. Summary
        summary = data.get("summary")
        if not summary or not isinstance(summary, str):
            data["summary"] = "Meeting processed."

        # 4. Participants Normalization
        participants = data.get("participants", [])
        if not isinstance(participants, list):
            participants = []

        org_indicators = {
            "department", "institute", "organization", "organisation",
            "corporation", "company", "inc.", "ltd.", "llc", "gmbh",
            "watershed", "foundation", "council of", "board of"
        }
        generic_non_participants = {"someone", "anyone", "everyone", "team", "all", "unknown", "none", "null", "n/a"}

        cleaned_participants = []
        for p in participants:
            if not isinstance(p, str):
                continue
            name = p.strip()
            if not name:
                continue
            name_lower = name.lower()
            if name_lower in generic_non_participants:
                continue
            if any(ind in name_lower for ind in org_indicators):
                continue
            cleaned_participants.append(name)

        data["participants"] = list(dict.fromkeys(cleaned_participants))

        # 5. Key Points Normalization
        kp = data.get("key_points", [])
        if isinstance(kp, list):
            data["key_points"] = [str(p).strip() for p in kp if str(p).strip()]
        else:
            data["key_points"] = []

        # 6. Decisions Normalization
        decisions = data.get("decisions", [])
        if not isinstance(decisions, list):
            decisions = []

        valid_decisions = []
        seen_decisions = set()
        for d in decisions:
            if isinstance(d, str) and d.strip():
                d_dict = {"decision": d.strip(), "context": None}
            elif isinstance(d, dict) and d.get("decision"):
                d_dict = {
                    "decision": str(d.get("decision")).strip(),
                    "context": str(d.get("context")).strip() if d.get("context") else None
                }
            else:
                continue

            dec_key = d_dict["decision"].lower()
            if dec_key not in seen_decisions:
                seen_decisions.add(dec_key)
                valid_decisions.append(d_dict)

        data["decisions"] = valid_decisions

        # 7. Action Items Normalization & Strict Filtering
        actions = data.get("action_items", [])
        if not isinstance(actions, list):
            actions = []

        valid_actions = []
        invalid_tasks = {"null", "none", "n/a", "no action", "no action items", "no action item", "tbd", "none."}

        for item in actions:
            if not isinstance(item, dict):
                continue

            task = item.get("task")
            if not task or not isinstance(task, str) or not task.strip():
                continue

            task_clean = task.strip()
            if task_clean.lower() in invalid_tasks:
                continue

            # Normalize owner
            owner = item.get("owner")
            if isinstance(owner, str):
                owner_clean = owner.strip()
                if owner_clean.lower() in {"null", "none", "unknown", "n/a", "not specified", "unassigned", "someone", "anyone", ""}:
                    owner = None
                else:
                    owner = owner_clean
            else:
                owner = None

            # Normalize deadline
            deadline = item.get("deadline")
            if isinstance(deadline, str):
                dl_clean = deadline.strip()
                if dl_clean.lower() in {"null", "none", "unknown", "n/a", "not specified", ""}:
                    deadline = None
                else:
                    deadline = dl_clean
            else:
                deadline = None

            # Normalize priority
            priority = item.get("priority", "Medium")
            if not isinstance(priority, str) or priority not in {"High", "Medium", "Low"}:
                priority = "Medium"

            # Normalize confidence
            try:
                conf = float(item.get("confidence", 0.85))
                conf = max(0.0, min(1.0, conf))
            except (ValueError, TypeError):
                conf = 0.85

            evidence = item.get("evidence")
            if evidence and isinstance(evidence, str):
                evidence = evidence.strip()
            else:
                evidence = None

            valid_actions.append({
                "task": task_clean,
                "owner": owner,
                "deadline": deadline,
                "priority": priority,
                "status": item.get("status", "Pending") or "Pending",
                "confidence": conf,
                "evidence": evidence
            })

        data["action_items"] = valid_actions

        return data