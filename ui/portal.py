"""Customer home, ticket collection and staff-reviewed support conversation."""
from html import escape
import streamlit as st
from backend import database, customer_workflow
from backend.config import CATEGORIES
from backend.workflow import STATUSES
from ui.style import hero, empty, ticket_table, styled_ticket_table, reset_fields
from ui.components import metric_cards, section_title, ticket_card, activity_timeline, icon, short_ref, conversation


def home(account, navigate, rows, updates):
    first_name = escape(account["name"].split()[0])
    st.markdown(f'<div class="fo-welcome"><div class="fo-eyebrow">{icon("sparkles",15)}YOUR SUPPORT SPACE</div><h1>Hi {first_name}.<br>How can we help you today?</h1><p>Tell us what happened with your order. Your conversation and every support update stay together here.</p></div>', unsafe_allow_html=True)
    with st.container(key="home_actions"):
        primary, secondary, _ = st.columns([1.2, 1.4, 2])
        primary.button("Raise Complaint", icon=":material/add:", type="primary", on_click=navigate, args=("Raise Complaint",), width="stretch")
        secondary.button("Open support assistant", icon=":material/auto_awesome:", on_click=navigate, args=("Support Assistant",), width="stretch")
    pending = sum(row["status"] not in ("Resolved", "Closed") for row in rows)
    metric_cards([("Total tickets", len(rows), "All your conversations", "inbox"),
                  ("In progress", pending, "Being followed up", "clock"),
                  ("Resolved", len(rows) - pending, "Resolved or closed", "check")])
    main, activity = st.columns([1.8, 1], gap="large")
    with main:
        section_title("Your recent complaints", "Latest conversations")
        if rows:
            for row in rows[:3]:
                ticket_card(row, navigate)
            st.button("View all my tickets", on_click=navigate, args=("My Tickets",), type="tertiary")
        else:
            empty("Your first conversation starts here", "Send a complaint when you need help with an order.")
        with st.expander("How does support work?"):
            st.write("Send your complaint. Support reviews the issue and publishes an update. Reply in your conversation, then confirm the outcome or reopen the ticket when needed.")
    with activity:
        section_title("Recent activity", "On your recent tickets")
        with st.container(border=True):
            activity_timeline(updates)
        st.button("Track Complaint", icon=":material/route:", on_click=navigate, args=("Track Complaint",), width="stretch")


def tickets_page(account, navigate):
    from ui.customer import ticket_details
    hero("Your conversations", "My complaints", "Find an order, continue a conversation or check a resolution.")
    rows = database.list_customer_tickets(account["customer_id"])
    if not rows:
        empty("No complaints yet", "When you send a complaint, you can follow its progress here.")
        st.button("Send my first complaint", type="primary", on_click=navigate, args=("Raise Complaint",))
        return
    search_col, category_col, status_col = st.columns([3, 1.2, 1.2])
    search = search_col.text_input("Search your tickets", placeholder="Search an order or ticket", key="my_search").strip().lower()
    category = category_col.selectbox("Filter by category", ["All", *CATEGORIES], key="my_category")
    status = status_col.selectbox("Filter by status", ["All", *STATUSES], key="my_status")
    st.button("Clear search and filters", type="tertiary", on_click=reset_fields, args=(("my_search", "my_category", "my_status"),))
    filtered = [row for row in rows if (category == "All" or row["category"] == category)
                and (status == "All" or row["status"] == status)
                and (not search or search in row["ticket_id"].lower() or search in row["order_id"].lower())]
    st.caption(f"{len(filtered)} conversations · Dates shown in IST")
    if not filtered:
        st.info("No complaints match your search. Clear the search and filters to see all your complaints.")
    for row in filtered:
        ticket_card(row, navigate, "collection")
    with st.expander("Table and download"):
        if filtered:
            st.dataframe(styled_ticket_table(filtered), hide_index=True, width="stretch")
        st.download_button("Download my ticket list", ticket_table(filtered).to_csv(index=False), "my_tickets.csv", "text/csv", disabled=not filtered)
    if filtered:
        with st.expander("Selected ticket details"):
            choices = {row["ticket_id"]: f"{row['order_id']} · {short_ref(row['ticket_id'])} · {row['status']}" for row in filtered}
            selected = st.selectbox("View a ticket receipt", list(choices), format_func=choices.get)
            ticket = database.get_customer_ticket(selected, account["customer_id"])
            if ticket:
                ticket_details(ticket, account["customer_id"])


def assistant_page(account, navigate):
    hero("AI-assisted support", "Your support conversation", "Ask about an order and follow the replies here. Support staff review AI-assisted replies before you receive them.")
    track, refund, new = st.columns(3)
    track.button("Track my order", icon=":material/route:", on_click=navigate, args=("Track Complaint",), width="stretch")
    refund.button("Help with a refund", icon=":material/currency_exchange:", on_click=_refund_start, args=(navigate,), width="stretch")
    new.button("Start a new complaint", icon=":material/add:", on_click=navigate, args=("Raise Complaint",), width="stretch")
    rows = database.list_customer_tickets(account["customer_id"])
    if not rows:
        empty("Let's start with your order", "Choose a suggestion above to send an issue to the support team.")
        return
    choices = {row["ticket_id"]: f"{row['order_id']} · {short_ref(row['ticket_id'])}" for row in rows}
    selected = st.selectbox("Conversation", list(choices), format_func=choices.get)
    ticket = database.get_customer_ticket(selected, account["customer_id"])
    history = customer_workflow.get_customer_history(selected, account["customer_id"])
    with st.container(border=True):
        with st.chat_message("user", avatar=":material/person:"):
            st.caption("Your original message")
            st.text(ticket["complaint_text"])
        conversation(history, account["customer_id"])
    if ticket["status"] in ("Resolved", "Closed"):
        st.info("Support recorded an outcome. Open the ticket to rate the resolution or reopen the issue.")
        st.button("Review resolution", on_click=navigate, args=("Track Complaint", selected), type="primary")
    else:
        message = st.chat_input("Add a question or an update for support", max_chars=2000, key=f"customer_assistant_{selected}")
        if message:
            try:
                with st.spinner("Adding your message…"):
                    customer_workflow.add_customer_reply(selected, account["customer_id"], message)
                st.session_state["notice"] = "Message sent. Support can prepare and review an AI-assisted reply."
                st.rerun()
            except (ValueError, PermissionError) as error:
                st.error(str(error))


def _refund_start(navigate):
    st.session_state["complaint_topic"] = "Refund"
    st.session_state.pop("receipt", None)
    navigate("Raise Complaint")
