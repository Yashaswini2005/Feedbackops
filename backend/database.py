"""SQLite stores new tickets separately from the synthetic training CSV."""
from contextlib import contextmanager
from datetime import datetime, timezone
import sqlite3
from backend.config import DB_PATH


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


@contextmanager
def connect(path=DB_PATH):
    path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(path, timeout=15)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    try:
        with connection:
            yield connection
    finally:
        connection.close()


def init_database(path=DB_PATH):
    with connect(path) as db:
        db.executescript("""
        CREATE TABLE IF NOT EXISTS customers (
            customer_id TEXT PRIMARY KEY, name TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE, password_hash TEXT NOT NULL,
            role TEXT NOT NULL CHECK(role IN ('customer', 'support'))
        );
        CREATE TABLE IF NOT EXISTS tickets (
            ticket_id TEXT PRIMARY KEY,
            customer_id TEXT NOT NULL REFERENCES customers(customer_id),
            customer_name TEXT NOT NULL, customer_email TEXT NOT NULL,
            order_id TEXT NOT NULL, complaint_text TEXT NOT NULL,
            selected_category TEXT, category TEXT NOT NULL,
            priority TEXT NOT NULL, assigned_team TEXT NOT NULL,
            amount REAL, status TEXT NOT NULL DEFAULT 'Open', created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS predictions (
            prediction_id INTEGER PRIMARY KEY,
            ticket_id TEXT NOT NULL UNIQUE REFERENCES tickets(ticket_id),
            category TEXT NOT NULL, confidence REAL NOT NULL,
            human_review INTEGER NOT NULL, model_version TEXT NOT NULL,
            processing_ms REAL NOT NULL, created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS ticket_updates (
            update_id INTEGER PRIMARY KEY,
            ticket_id TEXT NOT NULL REFERENCES tickets(ticket_id),
            status TEXT NOT NULL, note TEXT NOT NULL, created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS corrections (
            correction_id INTEGER PRIMARY KEY,
            ticket_id TEXT NOT NULL REFERENCES tickets(ticket_id),
            original_prediction TEXT NOT NULL, corrected_category TEXT NOT NULL,
            model_version TEXT NOT NULL,
            corrected_by TEXT NOT NULL REFERENCES customers(customer_id),
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS support_actions (
            action_id INTEGER PRIMARY KEY,
            ticket_id TEXT NOT NULL REFERENCES tickets(ticket_id),
            resolution_cycle INTEGER NOT NULL, action_type TEXT NOT NULL,
            outcome TEXT NOT NULL, mode TEXT NOT NULL CHECK(mode IN ('Verified', 'Simulated')),
            performed_by TEXT NOT NULL REFERENCES customers(customer_id),
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS feedback (
            feedback_id INTEGER PRIMARY KEY,
            ticket_id TEXT NOT NULL REFERENCES tickets(ticket_id),
            customer_id TEXT NOT NULL REFERENCES customers(customer_id),
            resolution_cycle INTEGER NOT NULL,
            solved INTEGER NOT NULL CHECK(solved IN (0, 1)),
            rating INTEGER NOT NULL CHECK(rating BETWEEN 1 AND 5),
            comment TEXT NOT NULL, created_at TEXT NOT NULL,
            UNIQUE(ticket_id, resolution_cycle)
        );
        CREATE TABLE IF NOT EXISTS generated_responses (
            generation_id INTEGER PRIMARY KEY,
            ticket_id TEXT NOT NULL REFERENCES tickets(ticket_id),
            model_id TEXT NOT NULL, model_revision TEXT NOT NULL,
            prompt_version TEXT NOT NULL, prompt_sha256 TEXT NOT NULL,
            extraction_status TEXT NOT NULL, response_status TEXT NOT NULL,
            extracted_json TEXT, raw_extraction TEXT, raw_response TEXT,
            generated_draft TEXT, edited_draft TEXT,
            error_message TEXT NOT NULL, generation_ms REAL NOT NULL,
            created_at TEXT NOT NULL, edited_by TEXT REFERENCES customers(customer_id),
            edited_at TEXT, published_at TEXT,
            requested_by TEXT REFERENCES customers(customer_id)
        );
        CREATE TABLE IF NOT EXISTS verified_labels (
            ticket_id TEXT PRIMARY KEY REFERENCES tickets(ticket_id),
            verified_category TEXT NOT NULL, model_version TEXT NOT NULL,
            verified_by TEXT NOT NULL REFERENCES customers(customer_id),
            verified_at TEXT NOT NULL, approved_for_training INTEGER NOT NULL DEFAULT 0
        );
        CREATE TABLE IF NOT EXISTS generation_context (
            generation_id INTEGER PRIMARY KEY REFERENCES generated_responses(generation_id),
            context_json TEXT NOT NULL,
            context_sha256 TEXT NOT NULL,
            created_at TEXT NOT NULL
        );
        """)
        # Small additive migrations preserve Phase 1 tickets and passwords.
        for table, additions in {
            "tickets": {"resolved_at": "TEXT", "closed_at": "TEXT",
                        "resolution_cycle": "INTEGER NOT NULL DEFAULT 0"},
            "ticket_updates": {"visibility": "TEXT NOT NULL DEFAULT 'public'",
                               "actor_id": "TEXT REFERENCES customers(customer_id)"},
            "generated_responses": {"requested_by": "TEXT REFERENCES customers(customer_id)",
                                    "validation_trace": "TEXT NOT NULL DEFAULT '[]'"},
        }.items():
            existing = {row["name"] for row in db.execute(f"PRAGMA table_info({table})")}
            for column, definition in additions.items():
                if column not in existing:
                    db.execute(f"ALTER TABLE {table} ADD COLUMN {column} {definition}")


def list_customer_tickets(customer_id, path=DB_PATH):
    with connect(path) as db:
        rows = db.execute("""SELECT ticket_id, order_id, category, priority, status, created_at
                             FROM tickets WHERE customer_id=? ORDER BY created_at DESC""",
                          (customer_id,)).fetchall()
        return [dict(row) for row in rows]


def get_customer_ticket(ticket_id, customer_id, path=DB_PATH):
    """Always check ownership, even if the caller knows a ticket ID."""
    with connect(path) as db:
        row = db.execute("""SELECT t.*, f.rating AS feedback_rating, f.comment AS feedback_comment,
                            f.solved AS feedback_solved FROM tickets t
                            LEFT JOIN feedback f ON f.ticket_id=t.ticket_id AND f.resolution_cycle=t.resolution_cycle AND f.customer_id=t.customer_id
                            WHERE t.ticket_id=? AND t.customer_id=?""",
                         (ticket_id, customer_id)).fetchone()
        return dict(row) if row else None
