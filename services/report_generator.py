from typing import Optional, List, Dict, Any
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    PageBreak,
    HRFlowable
)


class MeetingReportGenerator:

    def generate(
        self,
        analysis,
        transcript: str,
        output_path: str,
        speaker_transcript: Optional[List[Dict[str, Any]]] = None
    ):
        document = SimpleDocTemplate(
            output_path,
            pagesize=A4,
            rightMargin=36,
            leftMargin=36,
            topMargin=36,
            bottomMargin=36
        )

        styles = getSampleStyleSheet()

        # Custom Styles
        title_style = ParagraphStyle(
            "ReportTitle",
            parent=styles["Title"],
            alignment=TA_CENTER,
            fontSize=22,
            leading=26,
            textColor=colors.HexColor("#1E293B"),
            spaceAfter=10
        )

        subtitle_style = ParagraphStyle(
            "ReportSubtitle",
            parent=styles["Normal"],
            alignment=TA_CENTER,
            fontSize=11,
            leading=14,
            textColor=colors.HexColor("#64748B"),
            spaceAfter=20
        )

        section_heading = ParagraphStyle(
            "SectionHeading",
            parent=styles["Heading2"],
            fontSize=13,
            leading=16,
            textColor=colors.HexColor("#0F172A"),
            spaceBefore=14,
            spaceAfter=8,
            keepWithNext=True
        )

        body_style = ParagraphStyle(
            "Body",
            parent=styles["BodyText"],
            fontSize=9.5,
            leading=13.5,
            textColor=colors.HexColor("#334155")
        )

        bullet_style = ParagraphStyle(
            "Bullet",
            parent=body_style,
            leftIndent=12,
            spaceAfter=4
        )

        table_header_style = ParagraphStyle(
            "TableHeader",
            parent=styles["Normal"],
            fontSize=8.5,
            leading=11,
            textColor=colors.white,
            alignment=TA_LEFT
        )

        table_cell_style = ParagraphStyle(
            "TableCell",
            parent=body_style,
            fontSize=8,
            leading=11
        )

        story = []

        # ====================================================
        # HEADER & METADATA
        # ====================================================
        story.append(Paragraph("MEETING INTELLIGENCE REPORT", subtitle_style))
        story.append(Paragraph(analysis.meeting_title or "General Meeting", title_style))

        # Metadata table
        date_str = analysis.meeting_date or "Not specified"
        meta_data = [
            [
                Paragraph(f"<b>Date:</b> {date_str}", body_style),
                Paragraph(f"<b>Participants:</b> {len(analysis.participants)} identified", body_style),
                Paragraph(f"<b>Action Items:</b> {len(analysis.action_items)}", body_style)
            ]
        ]
        meta_table = Table(meta_data, colWidths=[170, 180, 170])
        meta_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#F1F5F9")),
            ("PADDING", (0, 0), (-1, -1), 8),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("LINEBELOW", (0, 0), (-1, -1), 1, colors.HexColor("#CBD5E1")),
            ("LINEABOVE", (0, 0), (-1, -1), 1, colors.HexColor("#CBD5E1")),
        ]))
        story.append(meta_table)
        story.append(Spacer(1, 15))

        # ====================================================
        # 1. EXECUTIVE SUMMARY
        # ====================================================
        story.append(Paragraph("1. Executive Summary", section_heading))
        story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor("#E2E8F0"), spaceAfter=8))
        story.append(Paragraph(analysis.summary or "No summary recorded.", body_style))
        story.append(Spacer(1, 12))

        # ====================================================
        # 2. PARTICIPANTS
        # ====================================================
        story.append(Paragraph("2. Participants", section_heading))
        story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor("#E2E8F0"), spaceAfter=8))

        if analysis.participants:
            for p in analysis.participants:
                story.append(Paragraph(f"• <b>{p}</b>", bullet_style))
        else:
            story.append(Paragraph("No participants explicitly identified in transcript.", body_style))
        story.append(Spacer(1, 12))

        # ====================================================
        # 3. KEY POINTS
        # ====================================================
        story.append(Paragraph("3. Key Discussion Points", section_heading))
        story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor("#E2E8F0"), spaceAfter=8))

        if analysis.key_points:
            for kp in analysis.key_points:
                story.append(Paragraph(f"• {kp}", bullet_style))
        else:
            story.append(Paragraph("No key points extracted.", body_style))
        story.append(Spacer(1, 12))

        # ====================================================
        # 4. DECISIONS
        # ====================================================
        story.append(Paragraph("4. Decisions Finalized", section_heading))
        story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor("#E2E8F0"), spaceAfter=8))

        if analysis.decisions:
            for dec in analysis.decisions:
                story.append(Paragraph(f"✓ <b>Decision:</b> {dec.decision}", bullet_style))
                if dec.context:
                    ctx_style = ParagraphStyle("DecContext", parent=body_style, leftIndent=24, fontSize=8.5, textColor=colors.HexColor("#475569"))
                    story.append(Paragraph(f"<i>Context:</i> {dec.context}", ctx_style))
                story.append(Spacer(1, 4))
        else:
            story.append(Paragraph("No formal decisions recorded.", body_style))
        story.append(Spacer(1, 12))

        # ====================================================
        # 5. ACTION ITEMS
        # ====================================================
        story.append(Paragraph("5. Project Action Items & Follow-ups", section_heading))
        story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor("#E2E8F0"), spaceAfter=8))

        if analysis.action_items:
            table_data = [[
                Paragraph("<b>Task</b>", table_header_style),
                Paragraph("<b>Owner</b>", table_header_style),
                Paragraph("<b>Deadline</b>", table_header_style),
                Paragraph("<b>Priority</b>", table_header_style),
                Paragraph("<b>Status</b>", table_header_style)
            ]]

            for act in analysis.action_items:
                table_data.append([
                    Paragraph(act.task, table_cell_style),
                    Paragraph(act.owner or "Unassigned", table_cell_style),
                    Paragraph(act.deadline or "None", table_cell_style),
                    Paragraph(act.priority, table_cell_style),
                    Paragraph(act.status, table_cell_style)
                ])

            act_table = Table(table_data, repeatRows=1, colWidths=[190, 85, 85, 75, 85])
            act_table.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1E293B")),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
                ("PADDING", (0, 0), (-1, -1), 5),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
            ]))
            story.append(act_table)
        else:
            story.append(Paragraph("No action items committed during this meeting.", body_style))
        story.append(Spacer(1, 16))

        # ====================================================
        # 6. TRANSCRIPT
        # ====================================================
        story.append(PageBreak())
        story.append(Paragraph("6. Meeting Transcript", section_heading))
        story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor("#E2E8F0"), spaceAfter=8))

        if speaker_transcript:
            for item in speaker_transcript:
                spk_name = item.get("speaker", "UNKNOWN")
                time_range = f"[{item.get('start', 0.0):.1f}s - {item.get('end', 0.0):.1f}s]"
                txt = item.get("text", "")
                story.append(Paragraph(f"<b>{spk_name}</b> <font color='#64748B' size='7.5'>{time_range}</font>: {txt}", body_style))
                story.append(Spacer(1, 4))
        else:
            story.append(Paragraph(transcript.replace("\n", "<br/>"), body_style))

        document.build(story)