"""Support screens display actual SQLite records, not synthetic dashboard values."""
from datetime import date
import pandas as pd
import streamlit as st
from pydantic import ValidationError
from backend import support
from backend.config import CATEGORIES
from backend.routing import TEAMS
from backend.workflow import STATUSES, PRIORITIES, TRANSITIONS, WORKFLOWS
from ui.genai import genai_panel
from ui.style import hero, badge, ticket_table, styled_ticket_table, reset_fields
from ui.charts import plot_counts
from ui.components import metric_cards, section_title, short_ref, readable_date, status_html
from html import escape


def dashboard(account_id, navigate=None):
    rows = support.list_support_tickets(account_id)
    pending = [row for row in rows if row["status"] not in ("Resolved", "Closed")]
    hero("Support overview", "Your team's support workspace", "Pick up the next conversation, keep customers informed and follow the work through to resolution.")
    if navigate:
        primary, health, control = st.columns([1.2, 1.4, 1.4])
        primary.button("Review complaints", icon=":material/inbox:", on_click=navigate, args=("Ticket Management",), type="primary", width="stretch")
        health.button("Check AI & service health", icon=":material/monitoring:", on_click=navigate, args=("MLOps Monitoring",), width="stretch")
        control.button("Open MLOps Control Center", icon=":material/model_training:", on_click=navigate, args=("MLOps Control Center",), width="stretch")
    metric_cards([("Pending", len(pending), "Open conversations", "inbox"),
                  ("High priority", sum(row["priority"] in ("High", "Critical") for row in pending), "High or critical open work", "clock"),
                  ("Resolved", sum(row["status"] in ("Resolved", "Closed") for row in rows), "Resolved or closed", "check"),
                  ("Total tickets", len(rows), "All saved complaints", "message")])
    if not rows:
        st.info("No live tickets yet. Submit a complaint using a customer account first.")
        return
    inbox, trends = st.tabs(["Needs attention", "Activity & trends"])
    with inbox:
        section_title("Next conversations", f"{len(pending)} pending")
        ranked = sorted(pending, key=lambda row: ({"Critical":0,"High":1,"Medium":2,"Low":3}.get(row["priority"], 4), row["created_at"]))
        for row in ranked[:5]:
            with st.container(key=f"ticket-card-staff-{row['ticket_id']}"):
                detail, action = st.columns([5, 1.4], vertical_alignment="center")
                detail.markdown(f'<div class="fo-ticket-meta"><span>{escape(short_ref(row["ticket_id"]))}</span>{status_html(row["status"])}{status_html(row["priority"])}</div><div class="fo-ticket-title">{escape(row["customer_name"])} · {escape(row["order_id"])}</div><div class="fo-ticket-sub">{escape(row["category"])} · {escape(readable_date(row["created_at"]))} IST</div>', unsafe_allow_html=True)
                if navigate:
                    action.button("Open ticket", key=f"staff_open_{row['ticket_id']}", icon=":material/arrow_forward:",
                                  on_click=navigate, args=("Ticket Management", row["ticket_id"]), width="stretch")
        if not pending:
            st.success("The current inbox is clear. All saved tickets have a recorded outcome.")
    with trends:
        frame = pd.DataFrame(rows)
        left, right = st.columns(2)
        with left:
            st.subheader("Complaint categories")
            plot_counts(frame.category.value_counts().reindex(CATEGORIES, fill_value=0))
        with right:
            st.subheader("Ticket statuses")
            plot_counts(frame.status.value_counts().reindex(STATUSES, fill_value=0))
        st.subheader("Daily complaint volume")
        daily = frame.groupby(pd.to_datetime(frame.created_at, utc=True).dt.date).size()
        daily.index = pd.to_datetime(daily.index)
        daily = daily.reindex(pd.date_range(daily.index.min(), daily.index.max(), freq="D"), fill_value=0)
        plot_counts(daily, kind="line")
        st.caption("Charts use saved ticket records. Daily volumes use UTC dates.")


def ticket_management(account_id):
    hero("Support workspace", "Manage complaints", "Find a complaint below. Open it to read the issue, record checks you performed, reply to the customer and save an outcome.")
    rows = support.list_support_tickets(account_id)
    if not rows:
        st.info("No complaints have been registered yet.")
        return
    search = st.text_input("Search tickets", placeholder="Ticket, order reference or customer name", key="queue_search").strip().lower()
    with st.expander("Filter complaints", expanded=False):
        review_only = st.checkbox("Show low-confidence tickets needing label review", key="queue_review")
        columns = st.columns(4)
        category = columns[0].selectbox("Category filter", ["All", *CATEGORIES], key="queue_category")
        priority = columns[1].selectbox("Priority filter", ["All", *PRIORITIES], key="queue_priority")
        status = columns[2].selectbox("Status filter", ["All", *STATUSES], key="queue_status")
        department = columns[3].selectbox("Department filter", ["All", *TEAMS.values()], key="queue_department")
        date_filter = st.checkbox("Filter by creation date", key="queue_dates")
        left, right = st.columns(2)
        dates = [date.fromisoformat(row["created_at"][:10]) for row in rows]
        start = left.date_input("From date (UTC)", min(dates), disabled=not date_filter)
        end = right.date_input("To date (UTC)", max(dates), disabled=not date_filter)
        st.button("Clear queue filters", on_click=reset_fields, args=(("queue_search", "queue_review", "queue_category", "queue_priority", "queue_status", "queue_department", "queue_dates"),))
    if date_filter and start > end:
        st.error("From date must be before or equal to To date.")
        return
    filtered = [row for row in rows
        if (category == "All" or row["category"] == category)
        and (priority == "All" or row["priority"] == priority)
        and (status == "All" or row["status"] == status)
        and (department == "All" or row["assigned_team"] == department)
        and (not search or any(search in str(row[key]).lower() for key in ("ticket_id", "order_id", "customer_name")))
        and (not review_only or (row["human_review"] and not row["label_verified"]))
        and (not date_filter or start <= date.fromisoformat(row["created_at"][:10]) <= end)]
    if not filtered:
        st.info("No complaints match. Select Clear queue filters above to return to the full list.")
        return
    columns = ["ticket_id", "customer_name", "order_id", "category", "priority", "assigned_team", "status", "created_at"]
    st.caption(f"Showing {len(filtered)} of {len(rows)} complaints. Choose an order below the list to open its workspace.")
    queue, workspace = st.tabs(["Complaint queue", "Ticket workspace"], default="Ticket workspace" if st.session_state.get("open_staff_workspace") else "Complaint queue")
    with queue:
        st.dataframe(styled_ticket_table(filtered, columns), hide_index=True, width="stretch")
        st.download_button("Download filtered ticket list", ticket_table(filtered, columns).to_csv(index=False), "support_tickets.csv", "text/csv")
        st.info("Open Ticket workspace to review an order, draft a response or record a resolution.")
    with workspace:
        choices = {row["ticket_id"]: f"{row['order_id']} · {row['customer_name']} · {row['status']} · {short_ref(row['ticket_id'])}" for row in filtered}
        if st.session_state.get("staff_ticket_selection") not in choices:
            st.session_state.pop("staff_ticket_selection", None)
        selected = st.selectbox("Open ticket", list(choices), format_func=choices.get, key="staff_ticket_selection")
        ticket = support.get_support_ticket(selected, account_id)
        _ticket_editor(ticket, account_id)



def _ticket_editor(ticket, account_id):
    overview_tab, work_tab, assistant_tab, history_tab = st.tabs(
        ["Overview", "Manage & resolve", "Response assistant", "Activity & feedback"],
        key=f"ticket_tabs_{ticket['ticket_id']}", on_change="rerun")
    with overview_tab:
        st.subheader("Ticket details")
        st.write("**Customer:**", ticket["customer_name"], "·", ticket["customer_email"])
        st.write("**Original complaint:**")
        st.text(ticket["complaint_text"])
        left, middle, right = st.columns(3)
        left.metric("Original ML prediction", ticket["original_prediction"])
        middle.metric("Prediction confidence", f"{ticket['confidence']:.1%}")
        right.metric("Current category", ticket["category"])
        st.caption(f"Model version: {ticket['model_version']}")
        if ticket["human_review"]:
            st.warning("The original prediction had low confidence. Review its category.")
        if ticket["corrections"]:
            with st.expander("Human correction history"):
                st.dataframe(pd.DataFrame(ticket["corrections"]), hide_index=True)
    with work_tab:
        st.caption("Work in this order: review the issue → save checks and customer updates → record the outcome → resolve. Nothing is saved until you select Save support changes.")
        if ticket['status'] in ('Open','Assigned'):
            if st.button("Start reviewing this ticket", key=f"start_{ticket['ticket_id']}"):
                fields = {key: ticket[key] for key in ('category','priority','assigned_team')}
                fields.update(status='Under Review', public_update='Our support team is reviewing your complaint.')
                support.update_ticket(ticket['ticket_id'], account_id, fields, max(item['update_id'] for item in ticket['history']))
                st.rerun()
        st.subheader("Support workflow")
        st.caption("To record an investigation or outcome, first choose an investigation status such as Under Review. Open tickets are registration records; final outcomes are required before resolution.")
        # Category is outside the form so the checklist and action choices refresh.
        category = st.selectbox("Review complaint category", list(CATEGORIES),
            index=list(CATEGORIES).index(ticket["category"]), key=f"category_{ticket['ticket_id']}")
        st.info(WORKFLOWS[category]["steps"])
        st.caption("Record only manually checked actions or explicitly simulated demonstration actions. The final action in the list is required for resolution.")
        revision = max(item["update_id"] for item in ticket["history"])
        revision_key = f"rendered_revision_{ticket['ticket_id']}"
        rendered_revision = st.session_state.get(revision_key, revision)
        nonce_key = f"edit_nonce_{ticket['ticket_id']}"
        nonce = st.session_state.get(nonce_key, 0)
        with st.form(f"support_edit_{ticket['ticket_id']}_{nonce}"):
            options = [ticket["status"], *TRANSITIONS[ticket["status"]]]
            new_status = st.selectbox("Ticket status", options)
            left, right = st.columns(2)
            priority = left.selectbox("Priority", list(PRIORITIES), index=list(PRIORITIES).index(ticket["priority"]))
            department = right.selectbox("Assigned department", list(TEAMS.values()),
                index=list(TEAMS.values()).index(TEAMS[category] if category != ticket["category"] else ticket["assigned_team"]))
            public = st.text_area("Customer-visible update", max_chars=2000)
            internal = st.text_area("Internal support note (hidden from customer)", max_chars=2000)
            action = st.selectbox("Record support action", ["No action", *WORKFLOWS[category]["actions"]])
            mode = st.radio("Action evidence", ["Simulated", "Verified"], horizontal=True)
            outcome = st.text_area("Action outcome / verification reference", max_chars=2000,
                help="Explain what was checked and the outcome. Do not enter card numbers, passwords or OTPs.")
            sent = st.form_submit_button("Save support changes", type="primary")
        if sent:
            try:
                support.update_ticket(ticket["ticket_id"], account_id,
                    {"category": category, "status": new_status, "priority": priority,
                     "assigned_team": department, "public_update": public, "internal_note": internal,
                     "action_type": None if action == "No action" else action,
                     "action_mode": mode, "action_outcome": outcome}, rendered_revision)
                st.session_state[nonce_key] = nonce + 1
                st.session_state["notice"] = "Support changes saved."
                st.rerun()
            except (ValueError, PermissionError, ValidationError) as error:
                st.error(str(error))
        st.session_state[revision_key] = revision
        st.button("Refresh ticket", key=f"refresh_{ticket['ticket_id']}")
        with st.expander("Verify the category for monitoring and training"):
            st.write("Save any category correction above first. Verification uses the ticket's saved category.")
            approved = st.checkbox("Approve this verified example for future training", key=f"approve_{ticket['ticket_id']}")
            if st.button("Confirm saved category is correct", key=f"verify_{ticket['ticket_id']}"):
                support.verify_ticket_label(ticket['ticket_id'], account_id, approved)
                st.success("Verified label saved. Retraining remains a separate manual step.")
    with assistant_tab:
        genai_panel(ticket, account_id)
    with history_tab:
        if ticket["actions"]:
            st.subheader("Recorded support actions")
            st.dataframe(pd.DataFrame(ticket["actions"]), hide_index=True, width="stretch")
        st.subheader("Ticket history")
        for item in ticket["history"]:
            with st.container(border=True):
                st.caption(f"{item['created_at']} · {item['status']} · {item['visibility']} · UTC")
                st.text(item["note"])
        if ticket["feedback"]:
            st.subheader("Customer feedback")
            st.dataframe(pd.DataFrame(ticket["feedback"]), hide_index=True)
