"""Customer-to-support workflow through real Streamlit widgets."""
from functools import partial
from streamlit.testing.v1 import AppTest
from backend.auth import create_account
from backend.config import ROOT
from backend.tickets import submit_complaint


def item(elements, label):
    return next(element for element in elements if element.label == label)


def test_support_resolution_and_customer_reopening_ui(database, artifact, complaint, monkeypatch):
    from backend import database as db_module, auth, tickets, support, customer_workflow, genai_service
    create_account("UI-SUPPORT", "UI Agent", "ui-support@example.com", "ui-support-pass", "support", database)
    ticket_id = submit_complaint(complaint, "C001", artifact, database)["ticket_id"]
    # All screens use the same temporary DB. No live user data is modified.
    for module, names in (
        (db_module, ("init_database", "get_customer_ticket", "list_customer_tickets")),
        (auth, ("authenticate",)), (tickets, ("submit_complaint",)),
        (support, ("list_support_tickets", "get_support_ticket", "update_ticket")),
        (customer_workflow, ("get_customer_history", "submit_resolution_feedback")),
        (genai_service, ("run_ticket_genai", "list_generations", "create_manual_draft", "save_response_draft", "publish_response")),
    ):
        for name in names:
            monkeypatch.setattr(module, name, partial(getattr(module, name), path=database))

    staff = AppTest.from_file(str(ROOT / "app.py"), default_timeout=30).run()
    item(staff.segmented_control, "Account type").set_value("Support staff").run()
    item(staff.text_input, "Account email").set_value("ui-support@example.com")
    item(staff.text_input, "Password").set_value("ui-support-pass")
    item(staff.button, "Sign in").click().run()
    assert not staff.exception
    assert item(staff.metric, "Total tickets").value == "1"
    item(staff.radio, "Navigation").set_value("Ticket Management").run()
    assert not staff.exception
    item(staff.selectbox, "Review complaint category").set_value("Refund").run()
    item(staff.selectbox, "Ticket status").set_value("Under Review")
    item(staff.text_area, "Internal support note (hidden from customer)").set_value("PRIVATE-STAFF-NOTE")
    item(staff.button, "Save support changes").click().run()
    assert not staff.exception
    assert support.get_support_ticket(ticket_id, "UI-SUPPORT")["corrections"]
    item(staff.selectbox, "Review complaint category").set_value("Payment").run()
    item(staff.button, "Save support changes").click().run()
    assert not staff.exception
    item(staff.selectbox, "Ticket status").set_value("Resolved")
    item(staff.text_area, "Customer-visible update").set_value("The demonstration issue has been resolved.")
    item(staff.button, "Save support changes").click().run()
    assert staff.error  # Resolution without evidence is refused.
    item(staff.selectbox, "Ticket status").set_value("Resolved")
    item(staff.selectbox, "Record support action").set_value("Payment outcome confirmation")
    item(staff.text_area, "Action outcome / verification reference").set_value("Simulated duplicate debit outcome checked for demo order.")
    item(staff.button, "Save support changes").click().run()
    assert not staff.exception
    assert support.get_support_ticket(ticket_id, "UI-SUPPORT")["status"] == "Resolved"

    customer = AppTest.from_file(str(ROOT / "app.py"), default_timeout=30).run()
    item(customer.text_input, "Account email").set_value("demo@example.com")
    item(customer.text_input, "Password").set_value("test-password-123")
    item(customer.button, "Sign in").click().run()
    item(customer.radio, "Navigation").set_value("Track Complaint").run()
    item(customer.text_input, "Ticket number").set_value(ticket_id)
    item(customer.button, "Find ticket").click().run()
    assert not customer.exception
    assert any('fo-status success' in block.value and 'Resolved' in block.value for block in customer.markdown)
    assert not any("PRIVATE-STAFF-NOTE" in str(text.value) for text in customer.text)
    assert any("Simulated support action" in str(text.value) for text in customer.text)
    item(customer.radio, "Was the issue solved?").set_value("No — reopen my ticket")
    item(customer.slider, "How would you rate the support?").set_value(2)
    item(customer.text_area, "Feedback (optional)").set_value("The issue still needs review.")
    item(customer.button, "Save resolution feedback").click().run()
    assert not customer.exception
    assert any('fo-status active' in block.value and 'Under Review' in block.value for block in customer.markdown)
    result = support.get_support_ticket(ticket_id, "UI-SUPPORT")
    assert result["feedback"][0]["rating"] == 2
    assert result["resolution_cycle"] == 1


def test_tracking_other_customers_ticket_is_blocked(database, artifact, complaint, monkeypatch):
    from backend import database as db_module, auth
    ticket_id = submit_complaint(complaint, "C001", artifact, database)["ticket_id"]
    for module, names in ((db_module, ("init_database", "get_customer_ticket", "list_customer_tickets")), (auth, ("authenticate",))):
        for name in names:
            monkeypatch.setattr(module, name, partial(getattr(module, name), path=database))
    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=30).run()
    item(app.text_input, "Account email").set_value("other@example.com")
    item(app.text_input, "Password").set_value("other-password-123")
    item(app.button, "Sign in").click().run()
    item(app.radio, "Navigation").set_value("Track Complaint").run()
    item(app.text_input, "Ticket number").set_value(ticket_id)
    item(app.button, "Find ticket").click().run()
    assert not app.exception
    assert app.warning
    assert not app.metric
