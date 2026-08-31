import streamlit as st
from services.action_tracker import ActionTracker
from ui.meeting_view import render_meeting_details


def render_history_page(tracker: ActionTracker):
    st.title("Meeting Archive & History")
    st.caption("Browse, inspect, and export minutes from previously processed meetings.")

    meetings = tracker.get_meetings()

    if not meetings:
        st.info("No meetings recorded yet. Process a meeting in the Studio to begin.")
        return

    search_query = st.text_input("Search historical meetings by title or summary", "")

    filtered_meetings = [
        m for m in meetings
        if not search_query or search_query.lower() in m["title"].lower() or (m.get("summary") and search_query.lower() in m["summary"].lower())
    ]

    st.write(f"Found **{len(filtered_meetings)}** meetings")
    st.write("")

    for m in filtered_meetings:
        m_id = m["id"]
        title = m["title"]
        m_date = m.get("meeting_date") or "Date not set"
        created_at = m.get("created_at") or ""
        action_count = m.get("action_count", 0)
        decision_count = m.get("decision_count", 0)

        with st.expander(f"#{m_id}: {title} — {m_date} ({action_count} actions | {decision_count} decisions)", expanded=False):
            details = tracker.get_meeting(m_id)

            if details:
                def handle_speaker_rename(old_spk, new_spk):
                    tracker.update_speaker_mapping(m_id, old_spk, new_spk)

                render_meeting_details(
                    meeting_data=details,
                    on_speaker_rename=handle_speaker_rename
                )

                confirm_delete = st.checkbox(
                    "I understand this permanently deletes the meeting record and its action items.",
                    key=f"confirm_del_meeting_{m_id}"
                )
                del_col1, del_col2 = st.columns([5, 1])
                if del_col2.button(
                    f"Delete Meeting #{m_id}",
                    key=f"del_meeting_{m_id}",
                    type="secondary",
                    disabled=not confirm_delete
                ):
                    tracker.delete_meeting(m_id)
                    current_meeting = st.session_state.get("current_meeting")
                    if current_meeting and current_meeting.get("meeting_id") == m_id:
                        del st.session_state["current_meeting"]
                    st.success(f"Meeting #{m_id} deleted.")
                    st.rerun()

    st.write("")
    with st.expander("Danger Zone / Reset Database", expanded=False):
        st.warning("This will permanently delete all meeting records, decisions, action items, and transcripts from the database.")
        if st.button("Clear Entire Database Archive", type="primary", key="clear_all_db_btn"):
            tracker.clear_all_meetings_and_actions()
            st.success("All meeting records and action items deleted successfully!")
            st.rerun()
