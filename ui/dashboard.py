import streamlit as st
import pandas as pd
from typing import Optional
from services.action_tracker import ActionTracker
from services.export import MeetingExportService


def render_action_tracker_page(tracker: ActionTracker):
    st.title("Project Action Tracker")
    st.caption("Track, assign, update, and manage action items across all meetings.")

    metrics = tracker.get_metrics()

    # KPI Top Metrics Row
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        st.html(f"""
        <div class="gradient-card">
            <p>Total Actions</p>
            <h2>{metrics['total_actions']}</h2>
        </div>
        """)
    with c2:
        st.html(f"""
        <div class="gradient-card">
            <p>Pending / In Progress</p>
            <h2>{metrics['pending']} / {metrics['in_progress']}</h2>
        </div>
        """)
    with c3:
        st.html(f"""
        <div class="gradient-card">
            <p>Completed</p>
            <h2>{metrics['completed']}</h2>
        </div>
        """)
    with c4:
        st.html(f"""
        <div class="gradient-card">
            <p>Overdue</p>
            <h2 style="color: {'#ef4444' if metrics['overdue'] > 0 else '#10b981'};">{metrics['overdue']}</h2>
        </div>
        """)
        
    st.html(f"""
    <div style="margin-top: 20px; margin-bottom: 20px;">
        <div style="display: flex; justify-content: space-between; margin-bottom: 5px;">
            <span style="font-weight: 600; color: #475569;">Completion Rate</span>
            <span style="font-weight: 700; color: #10b981;">{metrics['completion_rate']:.1f}%</span>
        </div>
        <div style="width: 100%; background-color: #e2e8f0; border-radius: 9999px; height: 12px; overflow: hidden;">
            <div style="width: {metrics['completion_rate']}%; background-image: linear-gradient(90deg, #3b82f6, #10b981); height: 100%; border-radius: 9999px; transition: width 1s ease-in-out;"></div>
        </div>
    </div>
    """)

    # Create New Action Item Modal
    with st.expander("Add New Action Item", expanded=False):
        with st.form("new_action_form", clear_on_submit=True):
            f_task = st.text_input("Task Description *", placeholder="e.g. Prepare security audit report")
            col_a1, col_a2, col_a3 = st.columns(3)
            f_owner = col_a1.text_input("Owner", placeholder="e.g. Rahul")
            f_deadline = col_a2.text_input("Deadline", placeholder="YYYY-MM-DD or e.g. Next Friday")
            f_priority = col_a3.selectbox("Priority", ["High", "Medium", "Low"], index=1)

            meetings_list = tracker.get_meetings()
            m_options = {"None": None}
            for m in meetings_list:
                m_options[f"#{m['id']} - {m['title']}"] = m["id"]

            f_meeting_label = st.selectbox("Assign to Meeting", list(m_options.keys()))
            f_meeting_id = m_options[f_meeting_label]

            submitted = st.form_submit_button("Save Action Item", type="primary")
            if submitted:
                if not f_task.strip():
                    st.error("Task description is required.")
                else:
                    m_title = f_meeting_label.split(" - ", 1)[-1] if f_meeting_id else "Manual"
                    tracker.add_action(
                        task=f_task.strip(),
                        owner=f_owner.strip() if f_owner else None,
                        deadline=f_deadline.strip() if f_deadline else None,
                        priority=f_priority,
                        status="Pending",
                        meeting_id=f_meeting_id,
                        meeting_title=m_title
                    )
                    st.success("Action item created successfully!")
                    st.rerun()

    # Search and Filter Controls
    owners_list = tracker.get_owners()
    filter_c1, filter_c2, filter_c3, search_c = st.columns([1, 1, 1, 2])

    status_filter = filter_c1.selectbox("Filter Status", ["All", "Pending", "In Progress", "Completed"], key="act_status_filter")
    owner_filter = filter_c2.selectbox("Filter Owner", ["All"] + owners_list, key="act_owner_filter")
    priority_filter = filter_c3.selectbox("Filter Priority", ["All", "High", "Medium", "Low"], key="act_pri_filter")
    search_text = search_c.text_input("Search tasks or meetings", "", key="act_search_box")

    # Fetch filtered actions
    actions = tracker.get_actions(
        status=status_filter,
        owner=owner_filter,
        priority=priority_filter,
        search_query=search_text
    )

    # Actions list & export toolbar
    toolbar_col1, toolbar_col2 = st.columns([3, 1])
    toolbar_col1.write(f"Showing **{len(actions)}** action items")

    if actions:
        exporter = MeetingExportService()
        csv_data = exporter.generate_actions_csv(actions)
        toolbar_col2.download_button(
            "Export to CSV",
            data=csv_data,
            file_name="action_items.csv",
            mime="text/csv",
            use_container_width=True
        )

    st.write("")

    if not actions:
        st.info("No matching action items found.")
    else:
        for act in actions:
            act_id = act["id"]
            task = act["task"]
            owner = act.get("owner") or "Unassigned"
            deadline = act.get("deadline") or "None"
            priority = act.get("priority", "Medium")
            status = act.get("status", "Pending")
            confidence = act.get("confidence", 0.85)
            evidence = act.get("evidence")
            m_title = act.get("meeting_title") or "General"

            dl_state = tracker.deadline_status(deadline, status)
            dl_color = "red" if dl_state == "Overdue" else ("orange" if dl_state == "Due today" else "gray")

            with st.container(border=True):
                head_col1, head_col2 = st.columns([3, 1])
                head_col1.markdown(f"#### #{act_id}: {task}")
                head_col2.markdown(f"**Meeting:** {m_title}")

                c1, c2, c3, c4 = st.columns([2, 2, 2, 2])
                c1.write(f"**Owner:** {owner}")
                c2.markdown(f"**Deadline:** {deadline} (:{dl_color}[{dl_state}])")
                c3.write(f"**Priority:** {priority}")

                # Inline Status Toggle
                current_status_idx = ["Pending", "In Progress", "Completed"].index(status) if status in ["Pending", "In Progress", "Completed"] else 0
                new_status = c4.selectbox(
                    "Status",
                    ["Pending", "In Progress", "Completed"],
                    index=current_status_idx,
                    key=f"status_select_{act_id}"
                )

                if new_status != status:
                    tracker.update_status(act_id, new_status)
                    st.rerun()

                if evidence:
                    with st.expander("Evidence"):
                        st.caption(f"_{evidence}_")

                # Action Operations (Delete/Edit)
                op_col1, op_col2 = st.columns([10, 1])
                if op_col2.button(":material/delete:", key=f"del_act_{act_id}", help="Delete action item"):
                    tracker.delete_action(act_id)
                    st.success("Action item deleted.")
                    st.rerun()
