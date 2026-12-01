import streamlit as st
from backend import auth
from ui.style import hero
from ui.components import initials
from html import escape


def help_page():
    hero("Help center", "Help & answers", "Find out how to send a complaint, check updates, reply to support or reopen an issue.")
    questions = [
        ("How do I raise a complaint?", "Choose Send a complaint, enter your order reference and explain what happened. Keep the ticket number shown after submission. Use Check complaint status or My complaints to follow updates. A ticket is the saved record of your complaint."),
        ("What information should I include?", "Include your order reference, the problem, when it happened and the help you need. Never include passwords, OTPs, complete card numbers or verification codes."),
        ("What do the ticket statuses mean?", "Open means registered; Assigned means routed to a team; Under Review means being investigated. Awaiting Customer asks you for more information. Escalated needs additional support. Resolved means support recorded an outcome. Closed means the resolution workflow is complete."),
        ("How do I reply to support?", "Open your ticket and use Reply to support. If support was awaiting your response, your reply moves the complaint back Under Review."),
        ("The issue is still unresolved. What should I do?", "On a Resolved or Closed ticket, submit resolution feedback and choose No — reopen my ticket. Your complaint returns to Under Review."),
        ("Does the app issue refunds or contact couriers?", "No. This academic prototype records manually checked or clearly simulated support actions. It is not connected to payment, delivery or account-recovery systems."),
        ("Who can see my complaint?", "Your signed-in customer account can see its own complaints and public updates. Support staff can manage tickets. Internal support notes are hidden from customers."),
    ]
    search = st.text_input("Search help", placeholder="Try 'refund', 'status' or 'reply'").strip().lower()
    matched = False
    for question, answer in questions:
        if not search or search in (question+answer).lower():
            matched = True
            with st.expander(question):
                st.write(answer)
    if not matched:
        st.info("No answers match that search. Try 'status', 'reply' or 'refund', or clear the search box to see every answer.")


def account_page(account):
    hero("Account settings", "My account", "View your name and email or change your sign-in password below.")
    profile, security = st.tabs(["Profile & appearance", "Password & security"])
    with profile:
        st.markdown(f'<div class="fo-workspace-label"><span class="fo-avatar">{escape(initials(account["name"]))}</span><div><strong>{escape(account["name"])}</strong><small>{escape(account["email"])}</small></div></div>', unsafe_allow_html=True)
        st.write("**Role:**", account["role"].title())
        with st.expander("Account reference"):
            st.code(account["customer_id"], language=None)
        st.session_state["settings_appearance"] = st.session_state.get("appearance", "Light")
        st.selectbox("Theme preference", ["Light", "Dark"], key="settings_appearance", on_change=_sync_appearance)
        st.caption("Your appearance choice applies to this browser session.")
    with security:
        with st.form("change_password"):
            st.subheader("Change password")
            old = st.text_input("Current password", type="password")
            new = st.text_input("New password", type="password", help="At least 10 characters.")
            confirmation = st.text_input("Confirm new password", type="password")
            if st.form_submit_button("Update password", type="primary"):
                try:
                    auth.change_password(account["customer_id"], old, new, confirmation)
                    st.success("Your password has been updated. Use the new password the next time you sign in.")
                except ValueError as error:
                    st.error(str(error))


def _sync_appearance():
    st.session_state["appearance"] = st.session_state["settings_appearance"]
