"""Role selection and everyday user journeys, with private temporary data."""
import pytest
from streamlit.testing.v1 import AppTest
from backend.config import ROOT
from backend.auth import create_account
from backend.tickets import submit_complaint
from backend.database import connect, get_customer_ticket, now
from tests.test_phase4_app import isolate, item


@pytest.mark.parametrize("email,password,chosen,correct,role", [
    ("demo@example.com", "test-password-123", "Support staff", "Customer", "customer"),
    ("ux-staff@example.com", "staff-password-123", "Customer", "Support staff", "support"),
])
def test_signin_choice_must_match_real_account(database, monkeypatch, email, password, chosen, correct, role):
    create_account("UX-S", "UX Staff", "ux-staff@example.com", "staff-password-123", "support", database)
    isolate(monkeypatch, database)
    app = AppTest.from_file(str(ROOT/"app.py"), default_timeout=30).run()
    item(app.segmented_control,"Account type").set_value(chosen).run()
    item(app.text_input,"Account email").set_value(email)
    item(app.text_input,"Password").set_value(password)
    item(app.button,"Sign in").click().run()
    assert not app.exception
    assert "customer" not in app.session_state
    assert any(f"Choose {correct}" in message.value for message in app.error)
    item(app.segmented_control,"Account type").set_value(correct).run()
    item(app.text_input,"Account email").set_value(email)
    item(app.text_input,"Password").set_value(password)
    item(app.button,"Sign in").click().run()
    assert not app.exception
    assert app.session_state["customer"]["role"] == role
    assert any(f"signed in as {correct.lower()}" in message.value for message in app.success)


def test_blank_signin_and_customer_only_signup(database, monkeypatch):
    from backend import auth
    isolate(monkeypatch, database)
    def unexpected(*args):
        raise AssertionError("Empty credentials should not reach authentication")
    monkeypatch.setattr(auth,"authenticate",unexpected)
    app = AppTest.from_file(str(ROOT/"app.py"), default_timeout=30).run()
    assert item(app.button,"Create customer account")
    item(app.button,"Sign in").click().run()
    assert any("Enter your email and password" in message.value for message in app.error)
    item(app.segmented_control,"Account type").set_value("Support staff").run()
    assert not app.exception
    assert not any(button.label == "Create customer account" for button in app.button)
    assert any(sub.value == "Support staff sign in" for sub in app.subheader)


def test_customer_can_clear_filters_and_open_complaint_without_typing_id(database, artifact, complaint, monkeypatch):
    ticket = submit_complaint(complaint,"C001",artifact,database)["ticket_id"]
    isolate(monkeypatch, database)
    app = AppTest.from_file(str(ROOT/"app.py"), default_timeout=30).run()
    item(app.text_input,"Account email").set_value("demo@example.com")
    item(app.text_input,"Password").set_value("test-password-123")
    item(app.button,"Sign in").click().run()
    item(app.radio,"Navigation").set_value("My Tickets").run()
    assert "Ticket number" in app.dataframe[0].value.columns
    item(app.text_input,"Search your tickets").set_value("NO-SUCH-ORDER").run()
    assert any("No complaints match" in message.value for message in app.info)
    item(app.button,"Clear search and filters").click().run()
    assert item(app.text_input,"Search your tickets").value == ""
    assert len(app.dataframe[0].value) == 1
    item(app.radio,"Navigation").set_value("Track Complaint").run()
    item(app.selectbox,"Choose one of your complaints").set_value(ticket).run()
    item(app.button,"Open selected complaint").click().run()
    assert not app.exception
    assert any(block.value == ticket for block in app.code)
    assert any("support team needs to review" in message.value for message in app.info)


def test_saved_feedback_is_shown_instead_of_a_duplicate_form(database, artifact, complaint, monkeypatch):
    ticket = submit_complaint(complaint,"C001",artifact,database)["ticket_id"]
    with connect(database) as db:
        db.execute("UPDATE tickets SET status='Closed' WHERE ticket_id=?",(ticket,))
        db.execute("INSERT INTO feedback(ticket_id,customer_id,resolution_cycle,solved,rating,comment,created_at) VALUES (?,'C001',0,1,5,'The issue is fixed',?)",(ticket,now()))
    assert get_customer_ticket(ticket,"C002",database) is None
    isolate(monkeypatch, database)
    app = AppTest.from_file(str(ROOT/"app.py"),default_timeout=30).run()
    item(app.text_input,"Account email").set_value("demo@example.com")
    item(app.text_input,"Password").set_value("test-password-123")
    item(app.button,"Sign in").click().run()
    item(app.radio,"Navigation").set_value("My Tickets").run()
    assert not app.exception
    assert any("feedback for this resolution has already been saved" in message.value for message in app.success)
    assert not any(button.label == "Save resolution feedback" for button in app.button)
    with connect(database) as db:
        db.execute("UPDATE tickets SET resolution_cycle=1,status='Under Review' WHERE ticket_id=?",(ticket,))
    assert get_customer_ticket(ticket,"C001",database)["feedback_rating"] is None
