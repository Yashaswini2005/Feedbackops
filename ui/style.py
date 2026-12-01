"""Shared, responsive customer and support presentation."""
from html import escape
import streamlit as st


def apply_style():
    from ui.theme import apply_theme
    apply_theme()


def brand(role="Order help, in one place"):
    st.markdown(f'<div class="fo-topbar"><div class="fo-brand"><span class="fo-mark" aria-hidden="true">F</span><div>FeedbackOps<small>Order complaints and customer support</small></div></div><span class="fo-pill">{escape(role)}</span></div>', unsafe_allow_html=True)


def hero(eyebrow, title, text):
    st.markdown(f'<div class="fo-hero"><div class="fo-eyebrow">{escape(eyebrow)}</div><h1>{escape(title)}</h1><p>{escape(text)}</p></div>', unsafe_allow_html=True)


def badge(text):
    colour = "green" if text in ("Resolved", "Closed") else "amber" if text in ("Escalated", "Awaiting Customer", "Critical", "High") else ""
    st.markdown(f'<span class="fo-badge {colour}">{escape(text)}</span>', unsafe_allow_html=True)


def empty(title, detail):
    st.markdown(f'<div class="fo-empty"><h3>{escape(title)}</h3><div class="fo-muted">{escape(detail)}</div></div>', unsafe_allow_html=True)


def reset_fields(keys):
    """Called before a rerun so filters return to their initial values."""
    for key in keys:
        st.session_state.pop(key, None)


def ticket_table(rows, columns=None):
    """Readable display labels without changing database field names."""
    import pandas as pd
    frame = pd.DataFrame(rows)
    if columns is not None:
        frame = frame.reindex(columns=columns)
    return frame.rename(columns={"ticket_id":"Ticket number", "customer_name":"Customer", "order_id":"Order reference",
        "category":"Issue category", "priority":"Priority", "assigned_team":"Support team", "status":"Status", "created_at":"Submitted at (UTC)"})


def customer_next_step(status):
    return {
        "Open": "Your complaint is saved. The support team needs to review it next. You can add details using Reply to support below.",
        "Assigned": "Your complaint has been assigned to a support team. Read any updates below, or add more details in Reply to support.",
        "Under Review": "Support is investigating your complaint. Updates will appear below. You can send more information using Reply to support.",
        "Awaiting Customer": "Support needs more information from you. Read the latest message and use Reply to support below.",
        "Escalated": "Your complaint needs an additional support review. Read the latest update below for any questions or next steps.",
        "Resolved": "Support recorded a resolution. Read the update below, then tell us whether the problem is solved in Resolution feedback.",
        "Closed": "This complaint is closed. You can still read the final updates and any saved resolution feedback below.",
    }.get(status, "Read the latest support update below.")


def styled_ticket_table(rows, columns=None):
    """Use readable status and priority colours while preserving the actual data."""
    frame = ticket_table(rows, columns)
    from ui.components import short_ref, readable_date
    if "Ticket number" in frame:
        frame["Ticket number"] = frame["Ticket number"].map(short_ref)
    if "Submitted at (UTC)" in frame:
        frame["Submitted at (UTC)"] = frame["Submitted at (UTC)"].map(readable_date)
        frame = frame.rename(columns={"Submitted at (UTC)": "Submitted (IST)"})
    colours = {
        "Open": ("#EEEBFA", "#53349D"), "Assigned": ("#E4EEFC", "#234F91"),
        "Under Review": ("#E4EEFC", "#234F91"), "Awaiting Customer": ("#FFF0CD", "#785000"),
        "Escalated": ("#FCE1E5", "#962B42"), "Resolved": ("#D7F4E8", "#145F43"),
        "Closed": ("#E6EBF1", "#36465B"), "High": ("#FFF0CD", "#785000"),
        "Critical": ("#FCE1E5", "#962B42"), "Medium": ("#EEEBFA", "#53349D"),
        "Low": ("#E6EBF1", "#36465B"),
    }

    def cell_style(value):
        background, foreground = colours.get(value, ("#FFFFFF", "#17233F"))
        return f"background-color: {background}; color: {foreground}; font-weight: 600"

    subset = [name for name in ("Status", "Priority") if name in frame.columns]
    return frame.style.map(cell_style, subset=subset)
