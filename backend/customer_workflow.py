from pydantic import BaseModel, ConfigDict, Field, StrictBool
from backend.config import DB_PATH
from backend.database import connect, now


class ResolutionFeedback(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    solved: StrictBool
    rating: int = Field(ge=1, le=5, strict=True)
    comment: str = Field(default="", max_length=2000)


def get_customer_history(ticket_id, customer_id, path=DB_PATH):
    """Ownership check plus public visibility check protect support-only notes."""
    with connect(path) as db:
        ticket = db.execute("SELECT 1 FROM tickets WHERE ticket_id=? AND customer_id=?",
                            (ticket_id, customer_id)).fetchone()
        if not ticket:
            return []
        return [dict(row) for row in db.execute("""SELECT status,note,created_at,actor_id FROM ticket_updates
            WHERE ticket_id=? AND visibility='public' ORDER BY update_id""", (ticket_id,))]


def submit_resolution_feedback(ticket_id, customer_id, data, expected_cycle, path=DB_PATH):
    feedback = ResolutionFeedback.model_validate(data)
    with connect(path) as db:
        db.execute("BEGIN IMMEDIATE")
        ticket = db.execute("SELECT * FROM tickets WHERE ticket_id=? AND customer_id=?",
                            (ticket_id, customer_id)).fetchone()
        if not ticket:
            raise PermissionError("This ticket is not available to your account.")
        if ticket["status"] not in ("Resolved", "Closed"):
            raise ValueError("Feedback is available after support resolves your ticket.")
        if expected_cycle != ticket["resolution_cycle"]:
            raise ValueError("This ticket has changed. Refresh it before submitting feedback.")
        if db.execute("SELECT 1 FROM feedback WHERE ticket_id=? AND resolution_cycle=?",
                      (ticket_id, expected_cycle)).fetchone():
            raise ValueError("Feedback has already been saved for this resolution.")
        stamp = now()
        db.execute("""INSERT INTO feedback
            (ticket_id,customer_id,resolution_cycle,solved,rating,comment,created_at)
            VALUES (?,?,?,?,?,?,?)""", (ticket_id, customer_id, expected_cycle,
            int(feedback.solved), feedback.rating, feedback.comment, stamp))
        if feedback.solved:
            status = "Closed"
            db.execute("UPDATE tickets SET status='Closed',closed_at=? WHERE ticket_id=?", (stamp, ticket_id))
            note = "Customer confirmed the issue was solved and closed the ticket."
        else:
            status = "Under Review"
            db.execute("""UPDATE tickets SET status='Under Review',resolved_at=NULL,closed_at=NULL,
                resolution_cycle=resolution_cycle+1 WHERE ticket_id=?""", (ticket_id,))
            note = "Customer reported the issue is unresolved. The ticket was reopened for support review."
        if feedback.comment:
            note += " Customer feedback: " + feedback.comment
        db.execute("""INSERT INTO ticket_updates
            (ticket_id,status,note,created_at,visibility,actor_id) VALUES (?,?,?,?, 'public',?)""",
            (ticket_id, status, note, stamp, customer_id))
        return status


def add_customer_reply(ticket_id, customer_id, text, path=DB_PATH):
    text = text.strip()
    if not 5 <= len(text) <= 2000:
        raise ValueError("Write a reply between 5 and 2,000 characters.")
    with connect(path) as db:
        db.execute("BEGIN IMMEDIATE")
        ticket = db.execute("SELECT * FROM tickets WHERE ticket_id=? AND customer_id=?", (ticket_id, customer_id)).fetchone()
        if not ticket:
            raise PermissionError("This ticket is not available in your account.")
        if ticket["status"] in ("Resolved", "Closed"):
            raise ValueError("Use resolution feedback to reopen a resolved complaint.")
        status = "Under Review" if ticket["status"] == "Awaiting Customer" else ticket["status"]
        db.execute("UPDATE tickets SET status=? WHERE ticket_id=?", (status, ticket_id))
        db.execute("""INSERT INTO ticket_updates
            (ticket_id,status,note,created_at,visibility,actor_id) VALUES (?,?,?,?, 'public',?)""",
            (ticket_id, status, "Customer reply: " + text, now(), customer_id))
