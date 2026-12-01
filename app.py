"""FeedbackOps application routing. Workflow logic lives in the existing services."""
import streamlit as st
from backend import database, support
from backend.classifier import load_model
from ui.auth import login_page
from ui.theme import apply_theme
from ui.shell import sidebar, topbar
from ui.components import recent_updates
from ui.portal import home, tickets_page, assistant_page
from ui.submission import submission_page
from ui.customer import track_ticket
from ui.support import dashboard, ticket_management
from ui.monitoring import monitoring_page
from ui.mlops import mlops_page
from ui.model_lab import model_lab_page
from ui.help import help_page, account_page

st.set_page_config(page_title="FeedbackOps | Customer care", page_icon=":material/forum:", layout="wide")
apply_theme()
database.init_database()


@st.cache_resource
def classifier():
    return load_model()


def go_to(page, ticket_id=None):
    if page == "Raise Complaint" and st.session_state.get("receipt"):
        for key in ("receipt", "complaint_order", "complaint_description"):
            st.session_state.pop(key, None)
    st.session_state["navigation"] = page
    if page == "Ticket Management":
        st.session_state["open_staff_workspace"] = ticket_id is not None
    if ticket_id:
        st.session_state["tracked_ticket"] = ticket_id
        if page == "Track Complaint":
            st.session_state["ticket_search"] = ticket_id
        if page == "Ticket Management":
            st.session_state["staff_ticket_selection"] = ticket_id


account = st.session_state.get("customer")
if not account:
    login_page()
    st.stop()

page = sidebar(account, go_to)
rows = (support.list_support_tickets(account["customer_id"]) if account["role"] == "support"
        else database.list_customer_tickets(account["customer_id"]))
updates = recent_updates(account, rows)
topbar(account, page, updates, go_to)
if "notice" in st.session_state:
    st.success(st.session_state.pop("notice"))

if account["role"] == "support":
    if page == "Support Dashboard":
        dashboard(account["customer_id"], go_to)
    elif page == "Ticket Management":
        ticket_management(account["customer_id"])
    elif page == "MLOps Monitoring":
        monitoring_page(account["customer_id"])
    elif page == "MLOps Control Center":
        mlops_page(account["customer_id"])
    elif page == "Model Lab":
        model_lab_page()
    elif page == "Help Center":
        help_page()
    else:
        account_page(account)
elif page == "Home":
    home(account, go_to, rows, updates)
elif page == "Raise Complaint":
    submission_page(account, classifier, go_to)
elif page == "Support Assistant":
    assistant_page(account, go_to)
elif page == "My Tickets":
    tickets_page(account, go_to)
elif page == "Track Complaint":
    track_ticket(account["customer_id"])
elif page == "Help Center":
    help_page()
else:
    account_page(account)
