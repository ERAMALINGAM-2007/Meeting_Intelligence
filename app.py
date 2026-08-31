import os
import sys

# Force UTF-8 output on Windows to prevent 'charmap' codec errors with
# Unicode characters (arrows, em-dashes, etc.) in print statements.
if sys.stdout and hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
if sys.stderr and hasattr(sys.stderr, "reconfigure"):
    try:
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

import streamlit as st
import pandas as pd
import plotly.express as px

from services.meeting_pipeline import MeetingPipeline
from services.action_tracker import ActionTracker
from services.rag import MeetingQAService
from config import WHISPER_MODEL, WHISPER_DEVICE, OLLAMA_MODEL, DB_PATH
from dotenv import load_dotenv
load_dotenv()

from ui.upload import render_upload_page
from ui.dashboard import render_action_tracker_page
from ui.history import render_history_page

# Page Configuration
st.set_page_config(
    page_title="Meeting Intelligence & Action Tracker",
    page_icon="🎯",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for Premium Design & Visual Polish
st.markdown("""
<style>
    /* Global Animations */
    @keyframes fadeInUp {
        from { opacity: 0; transform: translateY(20px); }
        to { opacity: 1; transform: translateY(0); }
    }
    .main .block-container {
        animation: fadeInUp 0.6s ease-out;
        padding-top: 2rem;
        padding-bottom: 2rem;
    }
    
    /* Graphic Components */
    @keyframes gradientShift {
        0% { background-position: 0% 50%; }
        50% { background-position: 100% 50%; }
        100% { background-position: 0% 50%; }
    }
    .gradient-card {
        background: linear-gradient(-45deg, #f8fafc, #e2e8f0, #f1f5f9, #cbd5e1);
        background-size: 400% 400%;
        animation: gradientShift 10s ease infinite;
        border: 1px solid #cbd5e1;
        border-radius: 12px;
        padding: 15px;
        text-align: center;
        box-shadow: 0 4px 6px rgba(0,0,0,0.05);
        transition: transform 0.3s ease, box-shadow 0.3s ease;
    }
    .gradient-card:hover {
        transform: translateY(-4px);
        box-shadow: 0 10px 15px rgba(0,0,0,0.1);
    }
    .gradient-card h2 {
        font-size: 2.2rem;
        font-weight: 800;
        margin: 0;
        color: #1e293b;
    }
    .gradient-card p {
        font-size: 1rem;
        color: #64748b;
        margin-bottom: 0;
        font-weight: 500;
    }

    @keyframes pulseGlow {
        0% { box-shadow: 0 0 0 0 rgba(59, 130, 246, 0.7); }
        70% { box-shadow: 0 0 0 10px rgba(59, 130, 246, 0); }
        100% { box-shadow: 0 0 0 0 rgba(59, 130, 246, 0); }
    }
    
    button[kind="primary"] {
        animation: pulseGlow 2s infinite;
        border-radius: 8px !important;
        font-weight: 600 !important;
        transition: transform 0.2s ease !important;
    }
    button[kind="primary"]:hover {
        transform: translateY(-2px) !important;
    }

    button[kind="secondary"] {
        border-radius: 8px !important;
        transition: all 0.3s ease !important;
    }
    button[kind="secondary"]:hover {
        transform: translateY(-2px) !important;
        box-shadow: 0 4px 6px rgba(0,0,0,0.05) !important;
    }

    div[data-testid="stVerticalBlockBorderWrapper"] {
        transition: transform 0.2s ease, box-shadow 0.2s ease;
        border-radius: 10px !important;
    }
    div[data-testid="stVerticalBlockBorderWrapper"]:hover {
        transform: translateY(-2px);
        box-shadow: 0 8px 12px rgba(0,0,0,0.05);
    }
    
    div[data-testid="stMetricValue"] {
        font-size: 1.8rem;
        font-weight: 700;
    }
</style>
""", unsafe_allow_html=True)


# ============================================================
# SERVICE INITIALIZATION (CACHED)
# ============================================================

@st.cache_resource
def get_pipeline():
    return MeetingPipeline(
        whisper_model=WHISPER_MODEL,
        whisper_device=WHISPER_DEVICE,
        ollama_model=OLLAMA_MODEL
    )


tracker = ActionTracker(db_path=DB_PATH)
qa_service = MeetingQAService(model_name=OLLAMA_MODEL)


# ============================================================
# SIDEBAR NAVIGATION
# ============================================================

with st.sidebar:
    st.title("🎯 Meeting Intelligence")
    st.caption("AI-Powered Meeting Minutes & Action Tracker")

    page = st.radio(
        "Navigation",
        [
            ":material/mic: Meeting Studio",
            ":material/task: Action Tracker",
            ":material/library_books: Meeting Archive",
            ":material/analytics: Analytics & Insights",
            ":material/forum: AI Meeting Assistant"
        ]
    )

    st.divider()
    st.subheader("⚙️ System Status")
    st.caption(f"• **STT:** Whisper `{WHISPER_MODEL}` ({WHISPER_DEVICE})")
    st.caption(f"• **Diarization:** PyAnnote Audio")
    st.caption(f"• **LLM:** Ollama `{OLLAMA_MODEL}`")
    st.caption(f"• **Database:** Local SQLite")
    st.caption("• **Inference Cost:** $0.00 (100% Local)")


# ============================================================
# ROUTING PAGES
# ============================================================

if page == ":material/mic: Meeting Studio":
    pipeline = get_pipeline()
    render_upload_page(pipeline=pipeline, tracker=tracker)

elif page == ":material/task: Action Tracker":
    render_action_tracker_page(tracker=tracker)

elif page == ":material/library_books: Meeting Archive":
    render_history_page(tracker=tracker)

elif page == ":material/analytics: Analytics & Insights":
    st.title("📊 Meeting & Action Analytics")
    st.caption("Interactive metrics on meeting productivity, action items workload, and completion velocity.")

    actions = tracker.get_actions()
    meetings = tracker.get_meetings()

    if not actions:
        st.info("No action items available yet to display analytics. Process a meeting to see live charts!")
    else:
        df = pd.DataFrame(actions)
        total = len(df)
        completed = len(df[df["status"] == "Completed"])
        pending = len(df[df["status"] == "Pending"])
        in_prog = len(df[df["status"] == "In Progress"])
        completion_rate = (completed / total * 100) if total > 0 else 0

        k1, k2, k3, k4 = st.columns(4)
        k1.metric("Total Action Items", total)
        k2.metric("Completed", completed)
        k3.metric("In Progress", in_prog)
        k4.metric("Completion Rate", f"{completion_rate:.1f}%")

        st.divider()

        ch1, ch2 = st.columns(2)

        # Status Chart
        with ch1:
            st.subheader("Status Breakdown")
            status_counts = df["status"].value_counts().reset_index()
            status_counts.columns = ["Status", "Count"]
            fig_status = px.pie(
                status_counts,
                names="Status",
                values="Count",
                color="Status",
                color_discrete_map={
                    "Completed": "#10B981",
                    "In Progress": "#3B82F6",
                    "Pending": "#F59E0B"
                },
                hole=0.4
            )
            st.plotly_chart(fig_status, use_container_width=True)

        # Workload by Owner Chart
        with ch2:
            st.subheader("Workload by Owner")
            df["owner_clean"] = df["owner"].fillna("Unassigned").replace("", "Unassigned")
            owner_counts = df["owner_clean"].value_counts().reset_index()
            owner_counts.columns = ["Owner", "Action Items"]
            fig_owner = px.bar(
                owner_counts,
                x="Owner",
                y="Action Items",
                color="Owner",
                title="Action Items Assigned per Person"
            )
            st.plotly_chart(fig_owner, use_container_width=True)

        ch3, ch4 = st.columns(2)

        # Priority Breakdown
        with ch3:
            st.subheader("Priority Distribution")
            pri_counts = df["priority"].value_counts().reset_index()
            pri_counts.columns = ["Priority", "Count"]
            fig_pri = px.bar(
                pri_counts,
                x="Priority",
                y="Count",
                color="Priority",
                color_discrete_map={"High": "#EF4444", "Medium": "#F59E0B", "Low": "#10B981"}
            )
            st.plotly_chart(fig_pri, use_container_width=True)

        # Overdue Tasks Analysis
        with ch4:
            st.subheader("Deadline Health")
            deadlines = [tracker.deadline_status(a.get("deadline"), a.get("status")) for a in actions]
            df["deadline_state"] = deadlines
            dl_counts = df["deadline_state"].value_counts().reset_index()
            dl_counts.columns = ["Deadline Status", "Count"]
            fig_dl = px.pie(
                dl_counts,
                names="Deadline Status",
                values="Count",
                hole=0.4
            )
            st.plotly_chart(fig_dl, use_container_width=True)

elif page == ":material/forum: AI Meeting Assistant":
    st.title("💬 Local AI Meeting Assistant")
    st.caption("Ask questions across all recorded meetings, decisions, and action items using local Ollama intelligence.")

    # Initialize chat history
    if "qa_messages" not in st.session_state:
        st.session_state["qa_messages"] = [
            {"role": "assistant", "content": "Hello! I am your AI Meeting Assistant. Ask me anything about your meetings, decisions, assignments, or deadlines."}
        ]

    for msg in st.session_state["qa_messages"]:
        with st.chat_message(msg["role"]):
            st.write(msg["content"])

    user_query = st.chat_input("Ask a question (e.g. 'What was decided about the database?', 'What are Priya's tasks?')...")

    if user_query:
        # Display user message
        st.session_state["qa_messages"].append({"role": "user", "content": user_query})
        with st.chat_message("user"):
            st.write(user_query)

        # Generate response using local QA Service
        with st.chat_message("assistant"):
            with st.spinner("Analyzing meeting repository..."):
                active_meeting = st.session_state.get("current_meeting")
                answer = qa_service.ask(user_query, active_meeting_context=active_meeting)
                st.write(answer)
                st.session_state["qa_messages"].append({"role": "assistant", "content": answer})