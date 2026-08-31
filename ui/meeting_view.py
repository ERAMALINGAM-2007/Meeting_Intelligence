import json
import streamlit as st
import pandas as pd
from typing import Dict, Any, Optional, List
from schemas.meeting import MeetingAnalysis, Decision, ActionItem
from services.export import MeetingExportService


def render_meeting_details(
    meeting_data: Dict[str, Any],
    on_speaker_rename=None,
    on_action_update=None,
    allow_db_save=False,
    on_db_save=None
):
    """
    Renders comprehensive meeting intelligence view:
    Header, Summary, Participants, Key Points, Decisions, Action Items, and Speaker Transcript.
    """
    analysis = meeting_data.get("analysis")
    transcript = meeting_data.get("transcript", "") or ""
    meeting_key = meeting_data.get("meeting_id") or meeting_data.get("id") or "current"

    # Parse and normalize speaker_transcript
    speaker_transcript_raw = meeting_data.get("speaker_transcript_list") or meeting_data.get("speaker_transcript") or []
    if isinstance(speaker_transcript_raw, str):
        try:
            parsed = json.loads(speaker_transcript_raw)
            speaker_transcript = parsed if isinstance(parsed, list) else []
        except Exception:
            speaker_transcript = []
    elif isinstance(speaker_transcript_raw, list):
        speaker_transcript = speaker_transcript_raw
    else:
        speaker_transcript = []

    # Ensure all segments are dicts
    speaker_transcript = [seg for seg in speaker_transcript if isinstance(seg, dict)]

    # Title & Metadata
    title = analysis.meeting_title if hasattr(analysis, "meeting_title") else meeting_data.get("title", "General Meeting")
    date_val = analysis.meeting_date if hasattr(analysis, "meeting_date") else meeting_data.get("meeting_date")
    summary = analysis.summary if hasattr(analysis, "summary") else meeting_data.get("summary", "")
    participants = analysis.participants if hasattr(analysis, "participants") else meeting_data.get("participants", [])
    key_points = analysis.key_points if hasattr(analysis, "key_points") else meeting_data.get("key_points", [])

    if hasattr(analysis, "decisions"):
        decisions = [d.model_dump() if hasattr(d, "model_dump") else d for d in analysis.decisions]
    else:
        decisions = meeting_data.get("decisions", [])

    if hasattr(analysis, "action_items"):
        action_items = [a.model_dump() if hasattr(a, "model_dump") else a for a in analysis.action_items]
    else:
        action_items = meeting_data.get("action_items", [])

    # Ensure structured MeetingAnalysis object is available for exports
    if analysis is None or not hasattr(analysis, "meeting_title"):
        analysis = MeetingAnalysis(
            meeting_title=title or "General Meeting",
            meeting_date=date_val,
            summary=summary or "",
            participants=participants or [],
            key_points=key_points or [],
            decisions=[
                Decision(decision=d.get("decision", ""), context=d.get("context"))
                if isinstance(d, dict) else Decision(decision=str(d))
                for d in decisions
            ],
            action_items=[
                ActionItem(
                    task=a.get("task", ""),
                    owner=a.get("owner"),
                    deadline=a.get("deadline"),
                    priority=a.get("priority", "Medium") or "Medium",
                    status=a.get("status", "Pending") or "Pending",
                    confidence=float(a.get("confidence", 0.85)) if a.get("confidence") is not None else 0.85,
                    evidence=a.get("evidence")
                ) if isinstance(a, dict) else a
                for a in action_items
            ]
        )

    st.markdown(f"## 🎯 {title}")
    meta_col1, meta_col2, meta_col3, meta_col4 = st.columns(4)
    meta_col1.caption(f"📅 **Date:** {date_val or 'Not specified'}")
    meta_col2.caption(f"👥 **Participants:** {len(participants)}")
    meta_col3.caption(f"⚖️ **Decisions:** {len(decisions)}")
    meta_col4.caption(f"✅ **Action Items:** {len(action_items)}")

    st.divider()

    # Save to Database Button if applicable
    if allow_db_save and on_db_save:
        if st.button("Save Meeting to Database", type="primary", key=f"save_meeting_btn_{meeting_key}"):
            on_db_save()

    # Tabs for structured viewing
    tab_summary, tab_actions, tab_decisions, tab_transcript, tab_speakers, tab_export = st.tabs([
        "📋 Executive Summary",
        f"✅ Action Items ({len(action_items)})",
        f"⚖️ Decisions ({len(decisions)})",
        "💬 Interactive Transcript",
        "🗣️ Speaker Identification",
        "📥 Export Minutes"
    ])

    # 1. SUMMARY TAB
    with tab_summary:
        st.subheader("Executive Summary")
        st.info(summary or "No summary available.")

        col_left, col_right = st.columns(2)
        with col_left:
            st.subheader("👥 Participants")
            if participants:
                for p in participants:
                    st.markdown(f"- 👤 **{p}**")
            else:
                st.caption("No participants explicitly identified.")

        with col_right:
            st.subheader("💡 Key Discussion Points")
            if key_points:
                for kp in key_points:
                    st.markdown(f"- {kp}")
            else:
                st.caption("No key points recorded.")

    # 2. ACTIONS TAB
    with tab_actions:
        st.subheader("Action Items & Follow-up Tasks")
        if not action_items:
            st.info("No action items committed during this meeting.")
        else:
            for idx, act in enumerate(action_items):
                with st.container(border=True):
                    col_t, col_p = st.columns([3, 1])
                    col_t.markdown(f"**#{idx + 1}: {act.get('task')}**")
                    p_badge = act.get('priority', 'Medium')
                    col_p.markdown(f"**Priority:** `{p_badge}` | **Status:** `{act.get('status', 'Pending')}`")

                    c1, c2, c3 = st.columns(3)
                    c1.write(f"👤 **Owner:** {act.get('owner') or 'Unassigned'}")
                    c2.write(f"📅 **Deadline:** {act.get('deadline') or 'None'}")
                    conf = act.get('confidence', 0.85)
                    c3.write(f"🎯 **Confidence:** {conf:.0%}" if isinstance(conf, float) else f"🎯 **Confidence:** {conf}")

                    if act.get("evidence"):
                        with st.expander("Supporting Evidence"):
                            st.caption(f"_{act.get('evidence')}_")

    # 3. DECISIONS TAB
    with tab_decisions:
        st.subheader("Finalized Decisions")
        if not decisions:
            st.info("No formal decisions identified in this meeting.")
        else:
            for idx, dec in enumerate(decisions):
                with st.container(border=True):
                    dec_text = dec.get("decision") if isinstance(dec, dict) else str(dec)
                    dec_ctx = dec.get("context") if isinstance(dec, dict) else None
                    st.markdown(f"**✓ #{idx + 1}: {dec_text}**")
                    if dec_ctx:
                        st.caption(f"**Context / Rationale:** {dec_ctx}")

    # 4. TRANSCRIPT TAB
    with tab_transcript:
        st.subheader("Speaker-Attributed Transcript")

        # Speaker filter & search
        distinct_speakers = sorted(list(set(seg.get("speaker", "UNKNOWN") for seg in speaker_transcript if isinstance(seg, dict)))) if speaker_transcript else []
        filter_col, search_col = st.columns([1, 2])
        selected_speaker = filter_col.selectbox(
            "Filter Speaker",
            ["All"] + distinct_speakers,
            key=f"spk_filter_view_{meeting_key}"
        )
        search_query = search_col.text_input(
            "Search transcript",
            "",
            key=f"transcript_search_view_{meeting_key}"
        )

        if speaker_transcript:
            for seg in speaker_transcript:
                if not isinstance(seg, dict):
                    continue
                spk = seg.get("speaker", "UNKNOWN")
                txt = seg.get("text", "")
                start_t = seg.get("start", 0.0)
                end_t = seg.get("end", 0.0)

                if selected_speaker != "All" and spk != selected_speaker:
                    continue
                if search_query and search_query.lower() not in txt.lower():
                    continue

                with st.chat_message("user" if "01" in spk or "Priya" in spk else "assistant", avatar="🗣️"):
                    st.markdown(f"**{spk}** `{start_t:.1f}s - {end_t:.1f}s`")
                    st.write(txt)
        else:
            st.text_area("Full Transcript", transcript, height=300)

    # 5. SPEAKER MAPPING TAB
    with tab_speakers:
        st.subheader("🗣️ Speaker Identification & Mapping")
        st.caption("Rename speaker IDs (e.g. `SPEAKER_00` → `Mayor Patrick Terrien`) to automatically update the transcript and action owners.")

        distinct_spks = sorted(list(set(seg.get("speaker", "UNKNOWN") for seg in speaker_transcript if isinstance(seg, dict)))) if speaker_transcript else []

        if not distinct_spks:
            st.info("No speaker segments to map.")
        else:
            for spk_id in distinct_spks:
                spk_col1, spk_col2, spk_col3 = st.columns([2, 3, 2])
                spk_col1.markdown(f"**Current Label:** `{spk_id}`")
                new_name = spk_col2.text_input(
                    f"Assign name for {spk_id}",
                    value=spk_id,
                    key=f"rename_input_{meeting_key}_{spk_id}"
                )
                if spk_col3.button(f"Update {spk_id}", key=f"btn_rename_{meeting_key}_{spk_id}"):
                    if on_speaker_rename and new_name and new_name != spk_id:
                        on_speaker_rename(spk_id, new_name)
                        st.success(f"Renamed {spk_id} → {new_name}!")
                        st.rerun()

    # 6. EXPORT TAB
    with tab_export:
        st.subheader("📥 Export Meeting Records")
        exporter = MeetingExportService()

        col_e1, col_e2, col_e3 = st.columns(3)

        # PDF Export
        pdf_path = "meeting_report.pdf"
        try:
            exporter.generate_pdf(analysis, transcript, pdf_path, speaker_transcript)
            with open(pdf_path, "rb") as f:
                col_e1.download_button("Download PDF Minutes", data=f, file_name=f"{title.replace(' ', '_')}_minutes.pdf", mime="application/pdf")
        except Exception as e:
            col_e1.error(f"PDF error: {e}")

        # Markdown Export
        try:
            md_content = exporter.generate_markdown(analysis, transcript, speaker_transcript)
            col_e2.download_button("Download Markdown", data=md_content, file_name=f"{title.replace(' ', '_')}_notes.md", mime="text/markdown")
        except Exception as e:
            col_e2.error(f"Markdown error: {e}")

        # JSON Export
        try:
            json_content = exporter.generate_json(analysis, transcript, speaker_transcript)
            col_e3.download_button("Download JSON Payload", data=json_content, file_name=f"{title.replace(' ', '_')}.json", mime="application/json")
        except Exception as e:
            col_e3.error(f"JSON error: {e}")
