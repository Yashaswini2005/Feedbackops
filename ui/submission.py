"""Guided complaint form and confirmation using the existing ticket service."""
import logging
from html import escape
import streamlit as st
from pydantic import ValidationError
from backend import tickets
from backend.config import CATEGORIES
from ui.style import hero
from ui.components import short_ref, icon, status_html


def receipt(ticket, navigate):
    st.success("Your complaint has been registered.")
    st.markdown(f'<div class="fo-welcome"><div class="fo-eyebrow">{icon("check",18)}COMPLAINT SAVED</div><h1>{escape(short_ref(ticket["ticket_id"]))}</h1><p>Your conversation is ready. The {escape(ticket["assigned_team"])} team can now review your issue.</p></div>', unsafe_allow_html=True)
    status, category, priority = st.columns(3)
    status.metric("Status", ticket["status"])
    category.metric("Category", ticket["category"])
    priority.metric("Suggested priority", ticket["priority"])
    with st.expander("Full ticket reference"):
        st.code(ticket["ticket_id"], language=None)
    st.button("Track Ticket", type="primary", icon=":material/arrow_forward:", on_click=navigate,
              args=("Track Complaint", ticket["ticket_id"]))
    st.button("Send another complaint", on_click=_clear_submission)


def _clear_submission():
    for key in ("receipt", "complaint_order", "complaint_description", "complaint_topic"):
        st.session_state.pop(key, None)


def submission_page(account, get_classifier, navigate):
    if st.session_state.get("receipt"):
        receipt(st.session_state["receipt"], navigate)
        return
    hero("Start a conversation", "Tell us what happened", "A few details help the right team understand your order issue and the help you need.")
    form_area, guidance = st.columns([2.15, 1], gap="large")
    with guidance:
        with st.container(border=True):
            st.markdown(f'<div class="fo-stat-icon">{icon("message")}</div>', unsafe_allow_html=True)
            st.subheader("A helpful first message")
            st.write("Include what went wrong, when it happened and what you would like help with.")
            st.caption("Keep passwords, OTPs and full card numbers out of the conversation.")
            st.divider()
            st.caption("WHAT HAPPENS NEXT")
            st.write("Your complaint gets a reference. Support reviews the issue and shares updates in the same conversation.")
    with form_area:
        with st.form("complaint", clear_on_submit=False):
            st.markdown('<div class="fo-form-step"><span>1</span><b>Your order</b></div>', unsafe_allow_html=True)
            order_id = st.text_input("Order ID", key="complaint_order", max_chars=100,
                                     placeholder="Order reference from your purchase confirmation")
            default_category = st.session_state.get("complaint_topic", "Let support identify it")
            selected = st.selectbox("Complaint category (optional)", ["Let support identify it", *CATEGORIES],
                index=(["Let support identify it", *CATEGORIES].index(default_category)))
            st.markdown('<div class="fo-form-step"><span>2</span><b>What happened?</b></div>', unsafe_allow_html=True)
            text = st.text_area("Complaint description", key="complaint_description", height=170, max_chars=4000,
                placeholder="For example, my order arrived with a cracked screen. I need help with a replacement.",
                help="Include the problem and the help you need. At least 10 characters.")
            has_amount = st.checkbox("Include a transaction amount")
            amount = st.number_input("Transaction amount (₹, optional)", min_value=0.0, max_value=10000000.0, step=100.0)
            with st.expander("Your contact details"):
                name = st.text_input("Customer name", value=account["name"], max_chars=100)
                email = st.text_input("Customer email", value=account["email"], disabled=True)
                customer_id = st.text_input("Customer ID", value=account["customer_id"], disabled=True)
            st.markdown('<div class="fo-form-step"><span>3</span><b>Send to support</b></div>', unsafe_allow_html=True)
            st.caption("Check your order reference and description. You can follow the updates after submission.")
            sent = st.form_submit_button("Submit Complaint", icon=":material/arrow_forward:", type="primary", width="stretch")
    if sent:
        try:
            artifact = get_classifier()
            with st.spinner("Saving your complaint and preparing it for support…"):
                ticket = tickets.submit_complaint({"customer_name": name, "customer_email": email,
                    "customer_id": customer_id, "order_id": order_id, "complaint_text": text,
                    "selected_category": None if selected == "Let support identify it" else selected,
                    "amount": amount if has_amount else None}, account["customer_id"], artifact)
            st.session_state["receipt"] = ticket
            st.rerun()
        except ValidationError as error:
            for issue in error.errors():
                st.error(f"{str(issue['loc'][0]).replace('_', ' ').capitalize()}: {issue['msg']}")
        except FileNotFoundError:
            st.error("The complaint service needs initial setup. Run python -m training.train in the project terminal.")
        except ValueError as error:
            st.error(str(error))
        except Exception:
            logging.exception("Complaint submission failed")
            st.error("We could not register your complaint. Please try again.")
