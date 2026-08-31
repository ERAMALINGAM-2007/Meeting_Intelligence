import json
import io
import pandas as pd
from typing import Optional, List, Dict, Any
from schemas.meeting import MeetingAnalysis
from services.report_generator import MeetingReportGenerator


class MeetingExportService:

    def __init__(self):
        self.report_generator = MeetingReportGenerator()

    def generate_pdf(
        self,
        analysis: MeetingAnalysis,
        transcript: str,
        output_path: str,
        speaker_transcript: Optional[List[Dict[str, Any]]] = None
    ) -> str:
        self.report_generator.generate(
            analysis=analysis,
            transcript=transcript,
            output_path=output_path,
            speaker_transcript=speaker_transcript
        )
        return output_path

    def generate_json(
        self,
        analysis: MeetingAnalysis,
        transcript: str,
        speaker_transcript: Optional[List[Dict[str, Any]]] = None
    ) -> str:
        data = {
            "meeting_title": analysis.meeting_title,
            "meeting_date": analysis.meeting_date,
            "summary": analysis.summary,
            "participants": analysis.participants,
            "key_points": analysis.key_points,
            "decisions": [d.model_dump() for d in analysis.decisions],
            "action_items": [a.model_dump() for a in analysis.action_items],
            "speaker_transcript": speaker_transcript or [],
            "raw_transcript": transcript
        }
        return json.dumps(data, indent=2)

    def generate_markdown(
        self,
        analysis: MeetingAnalysis,
        transcript: str,
        speaker_transcript: Optional[List[Dict[str, Any]]] = None
    ) -> str:
        md = []
        md.append(f"# 🎯 {analysis.meeting_title or 'Meeting Minutes'}\n")
        if analysis.meeting_date:
            md.append(f"**Date:** {analysis.meeting_date}  ")
        md.append(f"**Participants:** {', '.join(analysis.participants) if analysis.participants else 'None identified'}\n")
        md.append("---\n")

        md.append("## 📌 Executive Summary\n")
        md.append(f"{analysis.summary}\n")

        md.append("## 💡 Key Discussion Points\n")
        if analysis.key_points:
            for p in analysis.key_points:
                md.append(f"- {p}")
        else:
            md.append("_No key points recorded._")
        md.append("")

        md.append("## ⚖️ Decisions Made\n")
        if analysis.decisions:
            for d in analysis.decisions:
                md.append(f"- **{d.decision}**")
                if d.context:
                    md.append(f"  - _Context:_ {d.context}")
        else:
            md.append("_No formal decisions recorded._")
        md.append("")

        md.append("## ✅ Action Items & Follow-ups\n")
        if analysis.action_items:
            md.append("| Task | Owner | Deadline | Priority | Status | Evidence |")
            md.append("| :--- | :--- | :--- | :--- | :--- | :--- |")
            for a in analysis.action_items:
                owner = a.owner or "Unassigned"
                deadline = a.deadline or "None"
                evidence = (a.evidence or "").replace("\n", " ")
                md.append(f"| {a.task} | {owner} | {deadline} | {a.priority} | {a.status} | {evidence} |")
        else:
            md.append("_No action items identified._")
        md.append("")

        md.append("## 📝 Transcript\n")
        if speaker_transcript:
            for seg in speaker_transcript:
                spk = seg.get("speaker", "UNKNOWN")
                time_span = f"({seg.get('start', 0.0):.1f}s - {seg.get('end', 0.0):.1f}s)"
                txt = seg.get("text", "")
                md.append(f"**{spk}** `{time_span}`: {txt}\n")
        else:
            md.append(transcript)

        return "\n".join(md)

    def generate_actions_csv(self, action_items: List[Dict[str, Any]]) -> str:
        if not action_items:
            return "ID,Meeting,Task,Owner,Deadline,Priority,Status,Confidence,Evidence\n"
        df = pd.DataFrame(action_items)
        return df.to_csv(index=False)
