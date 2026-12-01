"""Draft editing/publication UI test with an explicitly fake local-model adapter."""
from functools import partial
import json
from streamlit.testing.v1 import AppTest
from backend.config import ROOT
from backend.auth import create_account
from backend.tickets import submit_complaint


def item(elements, label):
    return next(element for element in elements if element.label == label)


def test_staff_reviews_publishes_and_customer_reads_response(database, artifact, complaint, monkeypatch):
    from backend import genai, genai_service, database as db_module, auth, support, customer_workflow
    create_account("AI-UI", "AI Reviewer", "ai-ui@example.com", "ai-review-pass", "support", database)
    ticket_id = submit_complaint(complaint, "C001", artifact, database)["ticket_id"]
    def fake(instruction, text, tokens):
        if tokens == 140:
            return '{"issue":"Double payment deducted","amount":null,"order_status":null}'
        return "We are sorry about the duplicate payment you reported. Our support team will review the issue and provide an update."
    monkeypatch.setattr(genai, "get_generator", lambda: fake)
    for module, names in (
        (db_module, ("init_database", "get_customer_ticket", "list_customer_tickets")),
        (auth, ("authenticate",)), (support, ("list_support_tickets", "get_support_ticket", "update_ticket")),
        (customer_workflow, ("get_customer_history", "submit_resolution_feedback")),
        (genai_service, ("run_ticket_genai", "list_generations", "create_manual_draft", "save_response_draft", "publish_response")),
    ):
        for name in names:
            monkeypatch.setattr(module, name, partial(getattr(module, name), path=database))
    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=30).run()
    item(app.segmented_control, "Account type").set_value("Support staff").run()
    item(app.text_input, "Account email").set_value("ai-ui@example.com")
    item(app.text_input, "Password").set_value("ai-review-pass")
    item(app.button, "Sign in").click().run()
    item(app.radio, "Navigation").set_value("Ticket Management").run()
    item(app.button, "Generate / retry local AI").click().run()
    assert not app.exception
    assert "duplicate payment" in item(app.text_area, "Review / edit response draft").value
    original_id = item(app.selectbox, "Generation attempt").value
    revision = "Make the next step clearer and keep the reply short."
    app.chat_input[0].set_value(revision).run()
    assert not app.exception
    revised_id = item(app.selectbox, "Generation attempt").value
    assert revised_id != original_id
    evidence = genai_service.generation_evidence(revised_id, "AI-UI", path=database)
    assert json.loads(evidence["context_json"])["staff_revision_request"] == revision
    assert len(customer_workflow.get_customer_history(ticket_id, "C001")) == 1
    # Browsing older attempts must still work after automatically opening the revision.
    item(app.selectbox, "Generation attempt").set_value(original_id).run()
    assert not app.exception
    assert item(app.selectbox, "Generation attempt").value == original_id
    item(app.selectbox, "Generation attempt").set_value(revised_id).run()
    assert not app.exception
    edited = "Thank you for reporting the duplicate debit. Our payment team will review the complaint and provide an update."
    item(app.text_area, "Review / edit response draft").set_value(edited)
    item(app.button, "Save response draft").click().run()
    assert not app.exception
    assert len(customer_workflow.get_customer_history(ticket_id, "C001")) == 1
    item(app.button, "Publish reviewed response").click().run()
    assert app.error
    item(app.checkbox, "I reviewed the saved response and checked its claims").set_value(True)
    item(app.button, "Publish reviewed response").click().run()
    assert not app.exception
    assert edited in customer_workflow.get_customer_history(ticket_id, "C001")[-1]["note"]
    assert db_module.get_customer_ticket(ticket_id, "C001")["status"] == "Open"
    item(app.button, "Sign out").click().run()
    item(app.text_input, "Account email").set_value("demo@example.com")
    item(app.text_input, "Password").set_value("test-password-123")
    item(app.button, "Sign in").click().run()
    item(app.radio, "Navigation").set_value("Track Complaint").run()
    item(app.text_input, "Ticket number").set_value(ticket_id)
    item(app.button, "Find ticket").click().run()
    assert not app.exception
    assert any(edited in element.value for element in app.text)
    assert not any("Raw extraction" in element.value for element in app.caption)
