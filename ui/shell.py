"""Role-aware app shell using native navigation and popover controls."""
from html import escape
import streamlit as st
from ui.components import initials, activity_timeline
from ui.theme import theme_control

PAGE_NAMES = {
    "Home": "Home", "Raise Complaint": "Send a complaint", "Track Complaint": "Check complaint status",
    "My Tickets": "My complaints", "Support Assistant": "AI-assisted support",
    "Support Dashboard": "Support home", "Ticket Management": "Manage complaints",
    "MLOps Monitoring": "AI & service health", "MLOps Control Center": "MLOps Control Center",
    "Model Lab": "Test & improve AI", "Help Center": "Help & answers", "My Account": "My account",
}
PAGE_ICONS = {
    "Home": "space_dashboard", "Raise Complaint": "add_circle", "Track Complaint": "route",
    "My Tickets": "inbox", "Support Assistant": "forum", "Support Dashboard": "space_dashboard",
    "Ticket Management": "inbox", "MLOps Monitoring": "monitoring", "MLOps Control Center": "model_training",
    "Model Lab": "science", "Help Center": "help", "My Account": "account_circle",
}


def sidebar(account, navigate):
    staff = account["role"] == "support"
    options = (["Support Dashboard", "Ticket Management", "MLOps Monitoring", "MLOps Control Center", "Model Lab", "Help Center", "My Account"]
               if staff else ["Home", "Raise Complaint", "Support Assistant", "My Tickets", "Track Complaint", "Help Center", "My Account"])
    with st.sidebar:
        st.markdown('<div class="fo-sidebar-brand"><span class="fo-logo">F<span></span></span><b>FeedbackOps<small>Customer care workspace</small></b></div>', unsafe_allow_html=True)
        st.markdown(f'<div class="fo-workspace-label"><span class="fo-avatar">{escape(initials(account["name"]))}</span><div><strong>{escape(account["name"])}</strong><small>{"Support workspace" if staff else "Personal workspace"}</small></div></div>', unsafe_allow_html=True)
        st.caption("YOUR WORKSPACE")
        with st.container(key="workspace_navigation"):
            page = st.radio("Navigation", options, key="navigation", label_visibility="collapsed",
                format_func=lambda name: f":material/{PAGE_ICONS[name]}:  {PAGE_NAMES[name]}",
                on_change=lambda: navigate(st.session_state["navigation"]))
        st.divider()
        if staff:
            st.button("Open complaint list", icon=":material/inbox:", on_click=navigate, args=("Ticket Management",), width="stretch", type="primary")
        else:
            st.button("Send a new complaint", icon=":material/add:", on_click=navigate, args=("Raise Complaint",), width="stretch", type="primary")
            st.button("Check my complaint status", icon=":material/route:", on_click=navigate, args=("Track Complaint",), width="stretch")
        with st.expander("Workspace settings", icon=":material/tune:"):
            theme_control()
            st.button("My account", on_click=navigate, args=("My Account",), width="stretch")
            if st.button("Sign out", icon=":material/logout:", width="stretch"):
                st.session_state.clear()
                st.rerun()
        st.markdown('<div class="fo-sidebar-footer"><span class="fo-live-dot"></span>Local workspace</div>', unsafe_allow_html=True)
    return page


def topbar(account, page, updates, navigate):
    with st.container(key="workspace_topbar"):
        title, notices, profile = st.columns([5, 2, 1.3], vertical_alignment="center")
        title.markdown(f'<div class="fo-breadcrumb">{"Support workspace" if account["role"] == "support" else "Your workspace"}<span>/</span><b>{escape(PAGE_NAMES[page])}</b></div>', unsafe_allow_html=True)
        with notices.popover("Updates", icon=":material/notifications:", width="stretch"):
            st.subheader("Recent updates")
            st.caption("Public activity from your most recent tickets.")
            activity_timeline(updates, limit=5)
            st.button("Open conversations", on_click=navigate,
                      args=("Ticket Management" if account["role"] == "support" else "Support Assistant",), width="stretch")
        with profile.popover(initials(account["name"]), width="stretch"):
            st.write(account["name"])
            st.caption(account["email"])
            st.button("Account settings", on_click=navigate, args=("My Account",), width="stretch")
