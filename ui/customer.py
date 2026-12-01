import streamlit as st
from html import escape
from pydantic import ValidationError
from backend import database, customer_workflow
from ui.style import hero, badge, customer_next_step
from ui.components import short_ref, status_html, readable_date, conversation, progress_timeline


def ticket_details(ticket, customer_id):
    st.markdown(f'<div class="fo-ticket-meta"><span>{escape(short_ref(ticket["ticket_id"]))}</span>{status_html(ticket["status"])}</div><h2>Order {escape(ticket["order_id"])}</h2>', unsafe_allow_html=True)
    with st.expander("Ticket details and full reference"):
        st.code(ticket["ticket_id"], language=None)
        st.write("**Category:**", ticket["category"])
        st.write("**Support team:**", ticket["assigned_team"])
        st.write("**Submitted:**", readable_date(ticket["created_at"]), "IST")
    st.info(customer_next_step(ticket["status"]))
    history = customer_workflow.get_customer_history(ticket["ticket_id"], customer_id)
    st.subheader("Status timeline")
    progress_timeline(ticket, history)
    st.subheader("Support updates")
    with st.chat_message("user", avatar=":material/person:"):
        st.caption("Your original complaint")
        st.text(ticket["complaint_text"])
    conversation(history, customer_id)
    if ticket["status"] not in ("Resolved", "Closed"):
        with st.expander("Reply to support", expanded=ticket["status"] == "Awaiting Customer"):
            with st.form(f"reply_{ticket['ticket_id']}"):
                reply = st.text_area("Your reply", max_chars=2000, help="Do not include passwords, OTPs or payment-card details.")
                if st.form_submit_button("Send reply", type="primary"):
                    try:
                        customer_workflow.add_customer_reply(ticket["ticket_id"], customer_id, reply)
                        st.session_state["notice"] = "Your reply has been added to the ticket."
                        st.rerun()
                    except (ValueError, PermissionError) as error:
                        st.error(str(error))
    if ticket["status"] in ("Resolved", "Closed"):
        st.subheader("Resolution feedback")
        if ticket.get("feedback_rating") is not None:
            st.success("Thank you. Your feedback for this resolution has already been saved.")
            st.write(f"Your rating: {ticket['feedback_rating']} / 5")
            if ticket.get("feedback_comment"):
                st.text(ticket["feedback_comment"])
            return
        st.write("Confirming that the issue is solved closes the ticket. If it is still unresolved, it will reopen for support review.")
        with st.form(f"feedback_{ticket['ticket_id']}_{ticket['resolution_cycle']}"):
            solved = st.radio("Was the issue solved?", ["Yes", "No — reopen my ticket"])
            rating = st.slider("How would you rate the support?", 1, 5, 3)
            comment = st.text_area("Feedback (optional)", max_chars=2000)
            sent = st.form_submit_button("Save resolution feedback", type="primary")
        if sent:
            try:
                status = customer_workflow.submit_resolution_feedback(ticket["ticket_id"], customer_id,
                    {"solved": solved == "Yes", "rating": rating, "comment": comment}, ticket["resolution_cycle"])
                st.session_state["notice"] = f"Your feedback was saved. The ticket is now {status}."
                st.rerun()
            except (ValueError, PermissionError, ValidationError) as error:
                st.error(str(error))


def track_ticket(customer_id):
    hero("Your complaint updates", "Check complaint status", "Enter your ticket number to see progress, read support updates or send a reply. A ticket is the saved record of your complaint.")
    owned = database.list_customer_tickets(customer_id)
    if owned:
        choices = {row["ticket_id"]: f"{row['order_id']} · {row['category']} · {row['status']}" for row in owned}
        selected_id = st.selectbox("Choose one of your complaints", list(choices), index=None, placeholder="Select an order or complaint", format_func=choices.get)
        if st.button("Open selected complaint", disabled=selected_id is None):
            st.session_state["tracked_ticket"] = selected_id
            st.session_state["ticket_search"] = selected_id
        st.caption("Or enter the short display reference or full ticket number below.")
    else:
        st.info("Your complaints will appear here after your first submission. Choose Send a complaint from the menu to get started.")
    st.write("Only complaints belonging to your signed-in account can be viewed.")
    with st.form("track"):
        number = st.text_input("Ticket number", value=st.session_state.get("tracked_ticket", ""), key="ticket_search")
        searched = st.form_submit_button("Find ticket", type="primary")
    if searched:
        query = number.strip().upper()
        matches = [row["ticket_id"] for row in owned if short_ref(row["ticket_id"]) == query]
        if len(matches) > 1:
            st.warning("More than one ticket has this display reference. Choose the order above.")
            return
        st.session_state["tracked_ticket"] = matches[0] if matches else query
    selected = st.session_state.get("tracked_ticket")
    if selected:
        ticket = database.get_customer_ticket(selected, customer_id)
        if ticket:
            ticket_details(ticket, customer_id)
        else:
            st.warning("No matching ticket was found in your account.")
