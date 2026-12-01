"""Reusable presentation components. Ticket identifiers remain intact in callbacks."""
from datetime import datetime, timedelta, timezone
from html import escape
import streamlit as st

ICONS = {
    "message": '<path d="M21 11.5a8.4 8.4 0 0 1-.9 3.8 8.5 8.5 0 0 1-7.6 4.7 8.4 8.4 0 0 1-3.8-.9L3 21l1.9-5.7a8.4 8.4 0 0 1-.9-3.8 8.5 8.5 0 0 1 4.7-7.6 8.4 8.4 0 0 1 3.8-.9h.5a8.5 8.5 0 0 1 8 8v.5Z"/>',
    "sparkles": '<path d="m12 3 2.5 6.5L21 12l-6.5 2.5L12 21l-2.5-6.5L3 12l6.5-2.5L12 3Z"/><path d="m21 2 .5 1.5L23 4l-1.5.5L21 6l-.5-1.5L19 4l1.5-.5L21 2Z"/>',
    "check": '<circle cx="12" cy="12" r="9"/><path d="m8 12 3 3 5-6"/>',
    "clock": '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
    "inbox": '<path d="M4 4h16l2 10v6H2v-6L4 4Z"/><path d="M2 14h6l2 3h4l2-3h6"/>',
    "arrow": '<path d="M5 12h14m-6-6 6 6-6 6"/>',
    "shield": '<path d="M12 3 3 7v5c0 5 9 9 9 9s9-4 9-9V7l-9-4Z"/><path d="m8 12 3 3 5-6"/>',
}


def icon(name, size=20):
    return f'<svg width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{ICONS.get(name, ICONS["message"])}</svg>'


def short_ref(ticket_id):
    return "FB-" + ticket_id[3:11] if ticket_id.startswith("FB-") else ticket_id[:14]


def readable_date(value):
    try:
        stamp = datetime.fromisoformat(value.replace("Z", "+00:00"))
        stamp = stamp.replace(tzinfo=timezone.utc) if stamp.tzinfo is None else stamp
        return stamp.astimezone(timezone(timedelta(hours=5, minutes=30))).strftime("%d %b · %I:%M %p")
    except (ValueError, AttributeError):
        return str(value)


def status_html(status):
    tone = "success" if status in ("Resolved", "Closed") else "danger" if status in ("Critical", "Escalated") else "warning" if status in ("High", "Awaiting Customer") else "active"
    return f'<span class="fo-status {tone}"><i></i>{escape(status)}</span>'


def initials(name):
    return "".join(word[0] for word in name.split()[:2]).upper() or "F"


def metric_cards(items):
    for index, (column, item) in enumerate(zip(st.columns(len(items)), items)):
        label, value, detail, glyph = item
        with column, st.container(key=f"stat-card-{index}"):
            number, symbol = st.columns([5, 1])
            number.metric(label, f"{value:,}")
            symbol.markdown(f'<span class="fo-stat-icon">{icon(glyph)}</span>', unsafe_allow_html=True)
            st.caption(detail)


def section_title(title, detail=""):
    st.markdown(f'<div class="fo-section-title"><h3>{escape(title)}</h3><span>{escape(detail)}</span></div>', unsafe_allow_html=True)


def ticket_card(row, navigate, key_prefix="recent"):
    with st.container(key=f"ticket-card-{key_prefix}-{row['ticket_id']}"):
        left, right = st.columns([5, 2], vertical_alignment="center")
        with left:
            st.markdown(f'<div class="fo-ticket-meta"><span>{escape(short_ref(row["ticket_id"]))}</span>{status_html(row["status"])}</div><div class="fo-ticket-title">Order {escape(row["order_id"])}</div><div class="fo-ticket-sub">{escape(row["category"])}<span>·</span>{escape(readable_date(row["created_at"]))} IST</div>', unsafe_allow_html=True)
        right.button("View ticket", icon=":material/arrow_forward:", key=f"open-{key_prefix}-{row['ticket_id']}",
                     on_click=navigate, args=("Track Complaint", row["ticket_id"]), width="stretch")


def activity_timeline(updates, limit=4):
    if not updates:
        st.markdown(f'<div class="fo-quiet-empty">{icon("clock", 28)}<h4>Your updates will appear here</h4><p>Follow each conversation from the first message to its resolution.</p></div>', unsafe_allow_html=True)
        return
    for update in updates[:limit]:
        note = update["note"]
        preview = note[:150] + ("…" if len(note) > 150 else "")
        st.markdown(f'<div class="fo-activity"><span class="fo-activity-dot"></span><div><div class="fo-activity-heading">{escape(short_ref(update["ticket_id"]))}<small>{escape(readable_date(update["created_at"]))} IST</small></div><p>{escape(preview)}</p></div></div>', unsafe_allow_html=True)


def conversation(history, customer_id):
    for item in history:
        customer_message = item.get("actor_id") == customer_id or item["note"].startswith("Customer reply:")
        with st.chat_message("user" if customer_message else "assistant", avatar=":material/person:" if customer_message else ":material/support_agent:"):
            st.caption(("You" if customer_message else "Support") + " · " + readable_date(item["created_at"]) + " IST")
            st.text(item["note"].removeprefix("Customer reply: ").removeprefix("Support response: "))


def progress_timeline(ticket, history):
    stages = ("Open", "Assigned", "Under Review", "Resolved", "Closed")
    current = ticket["status"] if ticket["status"] in stages else "Under Review"
    current_index = stages.index(current)
    latest = {item["status"]: item["created_at"] for item in history}
    nodes = []
    for index, stage in enumerate(stages):
        active = index == current_index
        recorded = stage in latest
        style = "current" if active else "done" if recorded and index < current_index else "pending"
        title = ticket["status"] if active else stage
        stamp = readable_date(latest[stage]) if recorded else "Not recorded"
        if recorded and index > current_index:
            stamp = "Earlier outcome"
        nodes.append(f'<div class="fo-progress-node {style}"><span>{icon("check",13) if style == "done" else index+1}</span><b>{escape(title)}</b><small>{escape(stamp)}</small></div>')
    st.markdown('<div class="fo-progress-track">'+"".join(nodes)+'</div>', unsafe_allow_html=True)


def recent_updates(account, tickets):
    """Reuse ownership-checked services rather than reading another account's data."""
    from backend import customer_workflow, support
    updates = []
    for ticket in tickets[:3]:
        if account["role"] == "support":
            record = support.get_support_ticket(ticket["ticket_id"], account["customer_id"])
            history = [item for item in record["history"] if item.get("visibility", "public") == "public"] if record else []
        else:
            history = customer_workflow.get_customer_history(ticket["ticket_id"], account["customer_id"])
        updates.extend({**item, "ticket_id": ticket["ticket_id"], "order_id": ticket["order_id"]} for item in history[-3:])
    return sorted(updates, key=lambda item: item["created_at"], reverse=True)[:8]
