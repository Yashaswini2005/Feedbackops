"""Support permissions, ticket editing and auditable manual resolution actions."""
from pydantic import BaseModel, ConfigDict, Field, field_validator
from backend.config import DB_PATH, CATEGORIES
from backend.database import connect, now
from backend.routing import TEAMS
from backend.workflow import STATUSES, PRIORITIES, TRANSITIONS, WORKFLOWS


class SupportUpdate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    category: str
    priority: str
    assigned_team: str
    status: str
    public_update: str = Field(default="", max_length=2000)
    internal_note: str = Field(default="", max_length=2000)
    action_type: str | None = None
    action_outcome: str = Field(default="", max_length=2000)
    action_mode: str = "Simulated"

    @field_validator("category", "priority", "assigned_team", "status", "action_mode")
    @classmethod
    def allowed_values(cls, value, info):
        choices = {"category": CATEGORIES, "priority": PRIORITIES,
                   "assigned_team": tuple(TEAMS.values()), "status": STATUSES,
                   "action_mode": ("Verified", "Simulated")}
        if value not in choices[info.field_name]:
            raise ValueError(f"Unsupported {info.field_name}.")
        return value


def require_support(db, account_id):
    account = db.execute("SELECT role FROM customers WHERE customer_id=?", (account_id,)).fetchone()
    if not account or account["role"] != "support":
        raise PermissionError("Only signed-in support staff can perform this action.")


def list_support_tickets(account_id, path=DB_PATH):
    with connect(path) as db:
        require_support(db, account_id)
        return [dict(row) for row in db.execute("""SELECT t.*, p.confidence, p.human_review,
            (v.ticket_id IS NOT NULL) AS label_verified
            FROM tickets t JOIN predictions p ON p.ticket_id=t.ticket_id
            LEFT JOIN verified_labels v ON v.ticket_id=t.ticket_id
            ORDER BY t.created_at DESC, t.ticket_id""")]


def get_support_ticket(ticket_id, account_id, path=DB_PATH):
    with connect(path) as db:
        require_support(db, account_id)
        row = db.execute("""SELECT t.*, p.category AS original_prediction, p.confidence,
            p.human_review, p.model_version FROM tickets t
            JOIN predictions p ON p.ticket_id=t.ticket_id WHERE t.ticket_id=?""", (ticket_id,)).fetchone()
        if not row:
            return None
        result = dict(row)
        for key, table in (("history", "ticket_updates"), ("corrections", "corrections"),
                           ("actions", "support_actions"), ("feedback", "feedback")):
            result[key] = [dict(item) for item in db.execute(
                f"SELECT * FROM {table} WHERE ticket_id=? ORDER BY created_at, rowid", (ticket_id,))]
        return result


def update_ticket(ticket_id, account_id, data, expected_update_id, path=DB_PATH):
    """Save edits atomically; a stale browser tab cannot overwrite newer updates."""
    update = SupportUpdate.model_validate(data)
    with connect(path) as db:
        db.execute("BEGIN IMMEDIATE")
        require_support(db, account_id)
        ticket = db.execute("SELECT * FROM tickets WHERE ticket_id=?", (ticket_id,)).fetchone()
        if not ticket:
            raise ValueError("Ticket not found.")
        last_id = db.execute("SELECT MAX(update_id) FROM ticket_updates WHERE ticket_id=?", (ticket_id,)).fetchone()[0]
        if last_id != expected_update_id:
            raise ValueError("This ticket changed in another session. Refresh it before saving.")
        previous_status = ticket["status"]
        if update.status != previous_status and update.status not in TRANSITIONS[previous_status]:
            raise ValueError(f"Move {previous_status} tickets to an allowed next status.")
        cycle = ticket["resolution_cycle"]
        reopened = previous_status in ("Resolved", "Closed") and update.status == "Under Review"
        if reopened:
            cycle += 1
        stamp = now()
        if update.action_type:
            if update.status in ("Open", "Closed") or previous_status == "Closed":
                raise ValueError("Record actions while a ticket is being investigated.")
            if update.action_type not in WORKFLOWS[update.category]["actions"]:
                raise ValueError("Choose an action for the selected complaint category.")
            if len(update.action_outcome) < 10:
                raise ValueError("Describe the recorded action and its outcome (at least 10 characters).")
        elif update.action_outcome:
            raise ValueError("Choose an action type for this outcome.")

        # A recorded investigation alone is not a final resolution. Require a final
        # action for this category and this reopening cycle before marking resolved.
        final_action = WORKFLOWS[update.category]["actions"][-1]
        has_resolution = db.execute("""SELECT 1 FROM support_actions
            WHERE ticket_id=? AND resolution_cycle=? AND action_type=? LIMIT 1""",
            (ticket_id, cycle, final_action)).fetchone()
        if update.status == "Resolved" and (previous_status != "Resolved" or update.category != ticket["category"]):
            if not has_resolution and update.action_type != final_action:
                raise ValueError("Record the final outcome action for this category before resolving the ticket.")
            if not update.public_update:
                raise ValueError("Add a customer-visible resolution update before resolving the ticket.")

        changed = [label for key, label in (("category", "category"), ("priority", "priority"),
            ("assigned_team", "department"), ("status", "status")) if getattr(update, key) != ticket[key]]
        if not changed and not update.public_update and not update.internal_note and not update.action_type:
            raise ValueError("Make a change or add an update before saving.")
        if update.category != ticket["category"]:
            prediction = db.execute("SELECT * FROM predictions WHERE ticket_id=?", (ticket_id,)).fetchone()
            db.execute("""INSERT INTO corrections
                (ticket_id,original_prediction,corrected_category,model_version,corrected_by,created_at)
                VALUES (?,?,?,?,?,?)""", (ticket_id, prediction["category"], update.category,
                prediction["model_version"], account_id, stamp))
            db.execute("""INSERT INTO verified_labels VALUES (?,?,?,?,?,0)
                ON CONFLICT(ticket_id) DO UPDATE SET verified_category=excluded.verified_category,
                model_version=excluded.model_version,verified_by=excluded.verified_by,
                verified_at=excluded.verified_at,approved_for_training=0""",
                (ticket_id, update.category, prediction["model_version"], account_id, stamp))
        if update.action_type:
            db.execute("""INSERT INTO support_actions
                (ticket_id,resolution_cycle,action_type,outcome,mode,performed_by,created_at)
                VALUES (?,?,?,?,?,?,?)""", (ticket_id, cycle, update.action_type,
                update.action_outcome, update.action_mode, account_id, stamp))
            db.execute("""INSERT INTO ticket_updates
                (ticket_id,status,note,created_at,visibility,actor_id) VALUES (?,?,?,?, 'public',?)""",
                (ticket_id, update.status, f"{update.action_mode} support action: {update.action_type}. {update.action_outcome}", stamp, account_id))
        resolved_at = None if reopened else ticket["resolved_at"]
        closed_at = None if reopened else ticket["closed_at"]
        if update.status == "Resolved" and previous_status != "Resolved":
            resolved_at = stamp
        if update.status == "Closed" and previous_status != "Closed":
            closed_at = stamp
        db.execute("""UPDATE tickets SET category=?,priority=?,assigned_team=?,status=?,
            resolved_at=?,closed_at=?,resolution_cycle=? WHERE ticket_id=?""",
            (update.category, update.priority, update.assigned_team, update.status,
             resolved_at, closed_at, cycle, ticket_id))
        summary = "Support updated " + ", ".join(changed) + "." if changed else "Support review recorded."
        if reopened:
            summary = "Support reopened the complaint for a new review. " + summary
        if update.status == "Resolved":
            resolution_mode = update.action_mode if update.action_type == final_action else None
            if resolution_mode is None:
                existing_action = db.execute("""SELECT mode FROM support_actions
                    WHERE ticket_id=? AND resolution_cycle=? AND action_type=? ORDER BY action_id DESC LIMIT 1""",
                    (ticket_id, cycle, final_action)).fetchone()
                resolution_mode = existing_action["mode"] if existing_action else "Recorded"
            summary += f" Resolution is based on a {resolution_mode.lower()} support action."
        public_note = summary + (" " + update.public_update if update.public_update else "")
        db.execute("""INSERT INTO ticket_updates
            (ticket_id,status,note,created_at,visibility,actor_id) VALUES (?,?,?,?, 'public',?)""",
            (ticket_id, update.status, public_note, stamp, account_id))
        if update.internal_note:
            db.execute("""INSERT INTO ticket_updates
                (ticket_id,status,note,created_at,visibility,actor_id) VALUES (?,?,?,?, 'internal',?)""",
                (ticket_id, update.status, update.internal_note, stamp, account_id))


def verify_ticket_label(ticket_id, account_id, approved_for_training=False, path=DB_PATH):
    """Review correct predictions too, so live evaluation is not corrections-only."""
    with connect(path) as db:
        require_support(db, account_id)
        row = db.execute("""SELECT t.category,p.model_version FROM tickets t
            JOIN predictions p USING(ticket_id) WHERE t.ticket_id=?""", (ticket_id,)).fetchone()
        if not row:
            raise ValueError("Ticket not found.")
        db.execute("""INSERT INTO verified_labels VALUES (?,?,?,?,?,?)
            ON CONFLICT(ticket_id) DO UPDATE SET verified_category=excluded.verified_category,
            model_version=excluded.model_version,verified_by=excluded.verified_by,
            verified_at=excluded.verified_at,approved_for_training=excluded.approved_for_training""",
            (ticket_id, row["category"], row["model_version"], account_id, now(), int(approved_for_training)))
