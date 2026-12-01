"""Exercise actual Streamlit form widgets with a temporary private database."""
from streamlit.testing.v1 import AppTest
from functools import partial
from backend.auth import create_customer
from backend.config import ROOT
from backend.database import init_database, list_customer_tickets


def test_customer_submission_through_frontend(tmp_path, monkeypatch):
    import backend.database as database_module
    import backend.auth as auth_module
    import backend.tickets as tickets_module
    import backend.customer_workflow as workflow_module
    path = tmp_path / "ui.db"
    # Default arguments are set at import; wrappers direct UI calls to a test DB.
    monkeypatch.setattr(database_module, "init_database", lambda: init_database(path))
    original_list = database_module.list_customer_tickets
    original_get = database_module.get_customer_ticket
    monkeypatch.setattr(database_module, "list_customer_tickets", lambda cid: original_list(cid, path))
    monkeypatch.setattr(database_module, "get_customer_ticket", lambda tid, cid: original_get(tid, cid, path))
    original_auth = auth_module.authenticate
    monkeypatch.setattr(auth_module, "authenticate", lambda email, password: original_auth(email, password, path))
    original_submit = tickets_module.submit_complaint
    monkeypatch.setattr(tickets_module, "submit_complaint", lambda data, cid, artifact: original_submit(data, cid, artifact, path))
    # Tracking also reads the customer history service; it must use this test DB.
    for name in ("get_customer_history", "add_customer_reply", "submit_resolution_feedback"):
        monkeypatch.setattr(workflow_module, name, partial(getattr(workflow_module, name), path=path))
    init_database(path)
    create_customer("UI001", "UI Customer", "ui@example.com", "ui-password-123", path)
    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=20).run()
    assert not app.exception
    app.text_input[0].set_value("ui@example.com")
    app.text_input[1].set_value("ui-password-123")
    app.button[0].click().run()
    assert not app.exception
    app.radio[0].set_value("Raise Complaint").run()
    next(field for field in app.text_input if field.label == "Order ID").set_value("ORDER-UI-NEW")
    app.text_area[0].set_value("My payment was deducted twice, but I still have not received an order confirmation.")
    next(button for button in app.button if button.label == "Submit Complaint").click().run()
    assert not app.exception
    assert any("registered" in item.value for item in app.success)
    rows = original_list("UI001", path)
    assert len(rows) == 1
    assert rows[0]["category"] == "Payment"
    app.radio[0].set_value("My Tickets").run()
    assert not app.exception
    assert len(app.dataframe[0].value) == 1
    assert any("Complaint registered" in item.value for item in app.text)
    app.radio[0].set_value("Raise Complaint").run()
    app.text_area[0].set_value("")
    next(button for button in app.button if button.label == "Submit Complaint").click().run()
    assert app.error
    assert len(original_list("UI001", path)) == 1
