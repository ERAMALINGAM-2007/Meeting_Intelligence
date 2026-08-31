import os
import tempfile
import json
import streamlit as st
from services.meeting_pipeline import MeetingPipeline
from services.action_tracker import ActionTracker
from ui.meeting_view import render_meeting_details


def render_upload_page(pipeline: MeetingPipeline, tracker: ActionTracker):
    st.title("Meeting Intelligence Studio")
    st.caption("Upload meeting audio or paste a text transcript to generate structured minutes, decisions, and action items.")

    input_mode = st.radio("Choose Input Mode", [":material/upload_file: Audio File Upload", ":material/description: Direct Transcript Text"], horizontal=True)

    if input_mode == ":material/upload_file: Audio File Upload":
        uploaded_file = st.file_uploader(
            "Upload meeting recording",
            type=["wav", "mp3", "m4a", "mp4"],
            help="Supported formats: WAV, MP3, M4A, MP4"
        )

        if uploaded_file is not None:
            st.audio(uploaded_file, format=f"audio/{uploaded_file.name.split('.')[-1]}")

            col_btn, _ = st.columns([1, 3])
            process_btn = col_btn.button("Process Meeting Audio", type="primary", use_container_width=True)

            if process_btn:
                progress_bar = st.progress(0)
                graphic_placeholder = st.empty()
                graphic_placeholder.html("""
                <div style="display: flex; justify-content: center; margin: 20px 0;">
                    <div style="width: 40px; height: 40px; border: 4px solid #f3f3f3; border-top: 4px solid #3b82f6; border-radius: 50%; animation: spin 1s linear infinite;"></div>
                </div>
                <style>@keyframes spin { 0% { transform: rotate(0deg); } 100% { transform: rotate(360deg); } }</style>
                """)
                status_text = st.empty()

                def update_progress(msg, step, total):
                    pct = int(step / total * 100)
                    progress_bar.progress(pct)
                    status_text.info(f"Step {step}/{total}: {msg}")

                suffix = os.path.splitext(uploaded_file.name)[1]
                with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as temp_file:
                    temp_file.write(uploaded_file.getbuffer())
                    temp_path = temp_file.name

                try:
                    result = pipeline.process_audio(temp_path, progress_callback=update_progress)
                    graphic_placeholder.empty()
                    status_text.success("Meeting Processed Successfully!")
                    progress_bar.progress(100)

                    # Auto-save to database
                    analysis = result["analysis"]
                    m_id = tracker.add_meeting(
                        title=analysis.meeting_title,
                        summary=analysis.summary,
                        transcript=result["transcript"],
                        meeting_date=analysis.meeting_date,
                        speaker_transcript=result["speaker_transcript"],
                        duration_seconds=result.get("duration", 0.0),
                        participants=analysis.participants,
                        key_points=analysis.key_points,
                        decisions=[d.model_dump() for d in analysis.decisions],
                        action_items=[a.model_dump() for a in analysis.action_items]
                    )
                    result["meeting_id"] = m_id
                    st.session_state["current_meeting"] = result
                    st.toast(f"Meeting #{m_id} automatically saved to history!")

                except Exception as err:
                    graphic_placeholder.empty()
                    st.error(f"Error processing audio: {err}")
                    status_text.empty()
                finally:
                    if os.path.exists(temp_path):
                        os.remove(temp_path)

    else:
        sample_transcript = """Mayor Patrick Terrien: Thank you everyone. I call this Committee of the Whole meeting to order on March 10, 2026. All council is present. First, can I get approval for the agenda?
Deputy Mayor Glenn Fuel: I move to approve the agenda.
Mayor Patrick Terrien: Those in favor? That is unanimous. The agenda is approved.
Mayor Patrick Terrien: Next is the Rain Gardens project.
Melinda Warren: We were approached by IISD regarding the floating islands and rain gardens.
Councillor Andy Kaczynski: I will coordinate with the watershed team and deliver the technical report by next Friday.
Mayor Patrick Terrien: Thank you Andy. Let's make sure that is prioritized."""

        transcript_input = st.text_area(
            "Paste Meeting Transcript (with or without speaker names):",
            value=sample_transcript,
            height=220
        )

        if st.button("Analyze Transcript Intelligence", type="primary"):
            with st.spinner("Extracting structured intelligence with Local Ollama..."):
                try:
                    result = pipeline.process_transcript(transcript_input)
                    analysis = result["analysis"]
                    m_id = tracker.add_meeting(
                        title=analysis.meeting_title,
                        summary=analysis.summary,
                        transcript=result["transcript"],
                        meeting_date=analysis.meeting_date,
                        speaker_transcript=result["speaker_transcript"],
                        duration_seconds=result.get("duration", 0.0),
                        participants=analysis.participants,
                        key_points=analysis.key_points,
                        decisions=[d.model_dump() for d in analysis.decisions],
                        action_items=[a.model_dump() for a in analysis.action_items]
                    )
                    result["meeting_id"] = m_id
                    st.session_state["current_meeting"] = result
                    st.success("Meeting Transcript Analyzed & Saved!")
                except Exception as err:
                    st.error(f"Error analyzing transcript: {err}")

    # Display Current Meeting Result if available
    if "current_meeting" in st.session_state:
        st.divider()
        meeting_data = st.session_state["current_meeting"]

        def handle_speaker_rename(old_spk, new_spk):
            # Update in-memory speaker transcript
            if "speaker_transcript" in meeting_data:
                for seg in meeting_data["speaker_transcript"]:
                    if seg.get("speaker") == old_spk:
                        seg["speaker"] = new_spk

            # Update in database if saved
            if "meeting_id" in meeting_data:
                tracker.update_speaker_mapping(meeting_data["meeting_id"], old_spk, new_spk)

        render_meeting_details(
            meeting_data=meeting_data,
            on_speaker_rename=handle_speaker_rename
        )
