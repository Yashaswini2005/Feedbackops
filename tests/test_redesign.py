"""User journeys introduced by the frontend redesign, using isolated records."""
from types import SimpleNamespace
from streamlit.testing.v1 import AppTest
from backend import customer_workflow, database as db_module, tickets
from backend.auth import create_account
from backend.config import ROOT
from backend.tickets import submit_complaint
from ui.components import short_ref
from tests.test_phase4_app import isolate, item


def sign_in(email, password, role="Customer"):
    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=30).run()
    item(app.segmented_control, "Account type").set_value(role).run()
    item(app.text_input, "Account email").set_value(email)
    item(app.text_input, "Password").set_value(password)
    item(app.button, "Sign in").click().run()
    assert not app.exception
    return app


def test_customer_assistant_sends_a_real_ticket_reply_and_starter_routes(database, artifact, complaint, monkeypatch):
    ticket = submit_complaint(complaint, "C001", artifact, database)["ticket_id"]
    isolate(monkeypatch, database)
    app = sign_in("demo@example.com", "test-password-123")
    item(app.button, "Open support assistant").click().run()
    assert app.session_state["navigation"] == "Support Assistant"
    message = "My bank still shows both charges. Please review this update."
    app.chat_input[0].set_value(message).run()
    assert not app.exception
    assert any(message in row["note"] for row in customer_workflow.get_customer_history(ticket, "C001"))
    assert customer_workflow.get_customer_history(ticket, "C002") == []
    item(app.button, "Help with a refund").click().run()
    assert app.session_state["navigation"] == "Raise Complaint"
    assert item(app.selectbox, "Complaint category (optional)").value == "Refund"


def test_short_reference_search_remains_scoped_and_handles_collisions(database, artifact, complaint, monkeypatch):
    identifiers = iter(["AAAAAAAA" + "1" * 24, "AAAAAAAA" + "2" * 24, "AAAAAAAA" + "3" * 24])
    monkeypatch.setattr(tickets, "uuid4", lambda: SimpleNamespace(hex=next(identifiers)))
    owned = submit_complaint(complaint, "C001", artifact, database)["ticket_id"]
    other = {**complaint, "customer_id": "C002", "customer_name": "Other Customer", "customer_email": "other@example.com"}
    hidden = submit_complaint(other, "C002", artifact, database)["ticket_id"]
    isolate(monkeypatch, database)
    app = sign_in("demo@example.com", "test-password-123")
    item(app.radio, "Navigation").set_value("Track Complaint").run()
    item(app.text_input, "Ticket number").set_value(short_ref(owned))
    item(app.button, "Find ticket").click().run()
    assert not app.exception
    assert app.session_state["tracked_ticket"] == owned
    assert not any(hidden in code.value for code in app.code)
    submit_complaint(complaint, "C001", artifact, database)
    item(app.text_input, "Ticket number").set_value(short_ref(owned))
    item(app.button, "Find ticket").click().run()
    assert any("More than one ticket" in warning.value for warning in app.warning)


def test_staff_dashboard_opens_the_selected_ticket_workspace(database, artifact, complaint, monkeypatch):
    create_account("DESIGN-S", "Support Agent", "design@example.com", "design-password-123", "support", database)
    ticket = submit_complaint(complaint, "C001", artifact, database)["ticket_id"]
    isolate(monkeypatch, database)
    app = sign_in("design@example.com", "design-password-123", "Support staff")
    button = next(button for button in app.button if button.key == f"staff_open_{ticket}")
    button.click().run()
    assert not app.exception
    assert app.session_state["navigation"] == "Ticket Management"
    assert item(app.selectbox, "Open ticket").value == ticket
