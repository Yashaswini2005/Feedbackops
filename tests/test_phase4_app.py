from functools import partial
from streamlit.testing.v1 import AppTest
from backend.config import ROOT
from backend.auth import create_account
from backend.tickets import submit_complaint


def item(elements, label):
    return next(element for element in elements if element.label == label)


def isolate(monkeypatch, database):
    from backend import auth, database as db_module, support, monitoring, customer_workflow, genai_service
    for module, names in (
        (auth,("authenticate","register_customer","change_password")),
        (db_module,("init_database","list_customer_tickets","get_customer_ticket")),
        (support,("list_support_tickets","get_support_ticket","update_ticket","verify_ticket_label")),
        (monitoring,("monitoring_snapshot",)),
        (customer_workflow,("get_customer_history","submit_resolution_feedback","add_customer_reply")),
        (genai_service,("list_generations","run_ticket_genai","save_response_draft","publish_response","create_manual_draft")),
    ):
        for name in names:
            monkeypatch.setattr(module,name,partial(getattr(module,name),path=database))


def test_registration_account_password_and_help_ui(database, monkeypatch):
    from backend import auth
    isolate(monkeypatch,database)
    app=AppTest.from_file(str(ROOT/"app.py"),default_timeout=30).run()
    assert not app.exception
    item(app.text_input,"Your name").set_value("New UI Customer")
    item(app.text_input,"Email address").set_value("new-ui@example.com")
    item(app.text_input,"Create password").set_value("new-ui-account-pass")
    item(app.text_input,"Confirm password").set_value("new-ui-account-pass")
    item(app.button,"Create customer account").click().run()
    assert not app.exception
    assert app.session_state["customer"]["role"]=="customer"
    item(app.button,"Send a new complaint").click().run()
    assert not app.exception
    assert app.session_state["navigation"]=="Raise Complaint"
    assert item(app.button,"Submit Complaint")
    item(app.button,"Check my complaint status").click().run()
    assert not app.exception
    assert app.session_state["navigation"]=="Track Complaint"
    assert item(app.button,"Find ticket")
    item(app.radio,"Navigation").set_value("Help Center").run()
    item(app.text_input,"Search help").set_value("refund").run()
    assert not app.exception
    assert app.expander
    item(app.radio,"Navigation").set_value("My Account").run()
    item(app.text_input,"Current password").set_value("new-ui-account-pass")
    item(app.text_input,"New password").set_value("changed-ui-pass-123")
    item(app.text_input,"Confirm new password").set_value("changed-ui-pass-123")
    item(app.button,"Update password").click().run()
    assert not app.exception
    assert auth.authenticate("new-ui@example.com","changed-ui-pass-123")


def test_monitoring_and_label_review_ui(database, artifact, complaint, monkeypatch):
    from backend import monitoring
    create_account("UI-P4","Monitoring Agent","monitor-ui@example.com","monitoring-pass-123","support",database)
    ticket=submit_complaint(complaint,"C001",artifact,database)["ticket_id"]
    isolate(monkeypatch,database)
    app=AppTest.from_file(str(ROOT/"app.py"),default_timeout=30).run()
    item(app.segmented_control,"Account type").set_value("Support staff").run()
    item(app.text_input,"Account email").set_value("monitor-ui@example.com")
    item(app.text_input,"Password").set_value("monitoring-pass-123")
    item(app.button,"Sign in").click().run()
    item(app.radio,"Navigation").set_value("MLOps Monitoring").run()
    assert not app.exception
    assert item(app.metric,"Verified live accuracy").value=="Not enough data"
    item(app.button,"Open complaint list").click().run()
    assert app.session_state["navigation"]=="Ticket Management"
    item(app.checkbox,"Approve this verified example for future training").set_value(True)
    item(app.button,"Confirm saved category is correct").click().run()
    assert not app.exception
    assert monitoring.monitoring_snapshot("UI-P4")["verified_count"]==1
    item(app.radio,"Navigation").set_value("MLOps Monitoring").run()
    assert item(app.metric,"Verified live accuracy").value=="100.0%"
    item(app.radio,"Navigation").set_value("Model Lab").run()
    assert not app.exception
