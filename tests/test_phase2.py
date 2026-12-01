import sqlite3
import pytest
from pydantic import ValidationError
from backend.auth import create_account
from backend.database import connect, init_database, get_customer_ticket
from backend.tickets import submit_complaint
from backend.support import get_support_ticket, list_support_tickets, update_ticket
from backend.customer_workflow import get_customer_history, submit_resolution_feedback
from backend.routing import assign_team


@pytest.fixture
def support_account(database):
    create_account("S001", "Support Agent", "support@example.com", "support-pass-123", "support", database)
    return "S001"


@pytest.fixture
def ticket(database, artifact, complaint):
    return submit_complaint(complaint, "C001", artifact, database)["ticket_id"]


def edit(database, ticket, account, **changes):
    current = get_support_ticket(ticket, account, database)
    fields = {key: current[key] for key in ("category", "priority", "assigned_team", "status")}
    fields.update(changes)
    revision = max(item["update_id"] for item in current["history"])
    update_ticket(ticket, account, fields, revision, database)


def resolve(database, ticket, account):
    edit(database, ticket, account, status="Under Review", internal_note="Internal audit: only staff should see this.")
    edit(database, ticket, account, status="Resolved", action_type="Payment outcome confirmation",
         action_outcome="Demonstration transaction checked; duplicate debit reversal simulated.",
         action_mode="Simulated", public_update="The demonstration payment issue has been reviewed and resolved in simulation.")


def test_customer_cannot_access_support(database, ticket):
    with pytest.raises(PermissionError):
        list_support_tickets("C001", database)
    with pytest.raises(PermissionError):
        get_support_ticket(ticket, "C001", database)
    with pytest.raises(PermissionError):
        update_ticket(ticket, "C001", {"category": "Payment", "priority": "High",
            "assigned_team": "Payment Support", "status": "Under Review"}, 1, database)


def test_status_management_and_internal_notes(database, ticket, support_account):
    edit(database, ticket, support_account, status="Assigned", public_update="Your ticket was assigned.")
    edit(database, ticket, support_account, status="Under Review", internal_note="Hidden staff investigation.")
    edit(database, ticket, support_account, status="Awaiting Customer", public_update="Please supply an order reference.")
    edit(database, ticket, support_account, status="Escalated", assigned_team="General Support", priority="Critical")
    current = get_support_ticket(ticket, support_account, database)
    assert current["status"] == "Escalated"
    assert current["priority"] == "Critical"
    assert current["assigned_team"] == "General Support"
    assert any(item["note"] == "Hidden staff investigation." for item in current["history"])
    history = get_customer_history(ticket, "C001", database)
    assert not any(item["note"] == "Hidden staff investigation." for item in history)
    assert get_customer_history(ticket, "C002", database) == []


def test_human_correction_preserves_prediction(database, ticket, support_account):
    original = get_support_ticket(ticket, support_account, database)
    edit(database, ticket, support_account, category="Refund", assigned_team=assign_team("Refund"))
    corrected = get_support_ticket(ticket, support_account, database)
    assert corrected["category"] == "Refund"
    assert corrected["original_prediction"] == original["original_prediction"] == "Payment"
    assert corrected["corrections"][0]["model_version"] == original["model_version"]
    assert corrected["corrections"][0]["corrected_category"] == "Refund"
    assert corrected["corrections"][0]["corrected_by"] == support_account


def test_cannot_resolve_without_final_action(database, ticket, support_account):
    edit(database, ticket, support_account, status="Under Review")
    with pytest.raises(ValueError, match="final outcome"):
        edit(database, ticket, support_account, status="Resolved", public_update="Resolved.")
    edit(database, ticket, support_account, action_type="Transaction investigation",
         action_outcome="The demonstration reference was inspected.")
    with pytest.raises(ValueError, match="final outcome"):
        edit(database, ticket, support_account, status="Resolved", public_update="Resolved.")
    assert get_support_ticket(ticket, support_account, database)["status"] == "Under Review"


def test_resolution_and_customer_feedback(database, ticket, support_account):
    resolve(database, ticket, support_account)
    current = get_customer_ticket(ticket, "C001", database)
    assert current["resolved_at"]
    assert any("Simulated support action" in item["note"] for item in get_customer_history(ticket, "C001", database))
    status = submit_resolution_feedback(ticket, "C001", {"solved": True, "rating": 5, "comment": "Thank you."}, 0, database)
    assert status == "Closed"
    assert get_customer_ticket(ticket, "C001", database)["closed_at"]
    details = get_support_ticket(ticket, support_account, database)
    assert details["feedback"][0]["rating"] == 5
    with pytest.raises(ValueError, match="already"):
        submit_resolution_feedback(ticket, "C001", {"solved": True, "rating": 5}, 0, database)


def test_resolved_category_change_requires_matching_outcome(database, ticket, support_account):
    resolve(database, ticket, support_account)
    with pytest.raises(ValueError, match="final outcome"):
        edit(database, ticket, support_account, category="Refund", assigned_team="Refund Support")
    assert get_support_ticket(ticket, support_account, database)["category"] == "Payment"


def test_reopened_ticket_requires_new_resolution(database, ticket, support_account):
    resolve(database, ticket, support_account)
    result = submit_resolution_feedback(ticket, "C001", {"solved": False, "rating": 2, "comment": "Still not solved."}, 0, database)
    assert result == "Under Review"
    current = get_customer_ticket(ticket, "C001", database)
    assert current["resolution_cycle"] == 1 and current["resolved_at"] is None
    with pytest.raises(ValueError, match="final outcome"):
        edit(database, ticket, support_account, status="Resolved", public_update="Try the prior outcome.")
    edit(database, ticket, support_account, status="Resolved", action_type="Payment outcome confirmation",
         action_outcome="A new demonstration outcome was recorded after reopening.", public_update="Second simulated resolution.")
    submit_resolution_feedback(ticket, "C001", {"solved": True, "rating": 4}, 1, database)
    assert len(get_support_ticket(ticket, support_account, database)["feedback"]) == 2


def test_feedback_validation_and_privacy(database, ticket, support_account):
    with pytest.raises(ValueError, match="after support"):
        submit_resolution_feedback(ticket, "C001", {"solved": True, "rating": 3}, 0, database)
    resolve(database, ticket, support_account)
    with pytest.raises(PermissionError):
        submit_resolution_feedback(ticket, "C002", {"solved": True, "rating": 3}, 0, database)
    with pytest.raises(ValidationError):
        submit_resolution_feedback(ticket, "C001", {"solved": True, "rating": 6}, 0, database)


def test_stale_staff_update_is_rejected(database, ticket, support_account):
    current = get_support_ticket(ticket, support_account, database)
    revision = max(item["update_id"] for item in current["history"])
    edit(database, ticket, support_account, status="Assigned")
    with pytest.raises(ValueError, match="another session"):
        update_ticket(ticket, support_account, {"category": "Payment", "priority": "High",
            "assigned_team": "Payment Support", "status": "Under Review"}, revision, database)


def test_invalid_transition_and_action_are_atomic(database, ticket, support_account):
    with pytest.raises(ValueError):
        edit(database, ticket, support_account, status="Closed", category="Refund")
    assert get_support_ticket(ticket, support_account, database)["corrections"] == []
    edit(database, ticket, support_account, status="Under Review")
    with pytest.raises(ValueError, match="selected complaint category"):
        edit(database, ticket, support_account, action_type="Refund outcome confirmation", action_outcome="Wrong category action.")


def test_existing_phase1_database_migrates_without_data_loss(tmp_path):
    path = tmp_path / "old.db"
    with sqlite3.connect(path) as db:
        db.executescript("""
            CREATE TABLE customers (customer_id TEXT PRIMARY KEY, name TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE, password_hash TEXT NOT NULL, role TEXT NOT NULL);
            CREATE TABLE tickets (ticket_id TEXT PRIMARY KEY,customer_id TEXT NOT NULL,
                customer_name TEXT NOT NULL,customer_email TEXT NOT NULL,order_id TEXT NOT NULL,
                complaint_text TEXT NOT NULL,selected_category TEXT,category TEXT NOT NULL,
                priority TEXT NOT NULL,assigned_team TEXT NOT NULL,amount REAL,status TEXT NOT NULL,
                created_at TEXT NOT NULL);
            CREATE TABLE ticket_updates (update_id INTEGER PRIMARY KEY,ticket_id TEXT NOT NULL,
                status TEXT NOT NULL,note TEXT NOT NULL,created_at TEXT NOT NULL);
            INSERT INTO customers VALUES ('OLD','Old Customer','old@example.com','existing-hash','customer');
            INSERT INTO tickets VALUES ('OLD-TICKET','OLD','Old Customer','old@example.com','OLD-ORDER',
                'Old complaint text',NULL,'Payment','High','Payment Support',100,'Open','2026-10-01T10:00:00+00:00');
            INSERT INTO ticket_updates VALUES (1,'OLD-TICKET','Open','Existing note','2026-10-01T10:00:00+00:00');
        """)
    init_database(path)
    init_database(path)
    assert get_customer_ticket("OLD-TICKET", "OLD", path)["resolution_cycle"] == 0
    assert get_customer_history("OLD-TICKET", "OLD", path)[0]["note"] == "Existing note"
    with connect(path) as db:
        assert db.execute("SELECT password_hash FROM customers").fetchone()[0] == "existing-hash"
