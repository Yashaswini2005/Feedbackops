import pytest
from pydantic import ValidationError
from backend.auth import authenticate
from backend.classifier import predict_complaint
from backend.config import CATEGORIES
from backend.database import connect, get_customer_ticket, list_customer_tickets
from backend.routing import assign_team, suggest_priority
from backend.tickets import submit_complaint
from backend.validation import ComplaintInput


@pytest.mark.parametrize("field,value", [("complaint_text", ""), ("complaint_text", "    "),
    ("customer_email", "bad"), ("amount", -1), ("amount", float("nan")),
    ("order_id", ""), ("selected_category", "Invented")])
def test_invalid_input(complaint, field, value):
    complaint[field] = value
    with pytest.raises(ValidationError):
        ComplaintInput.model_validate(complaint)


@pytest.mark.parametrize("category", CATEGORIES)
def test_routing(category):
    assert assign_team(category).endswith("Support")


def test_priority():
    assert suggest_priority("Unauthorized payment", "Payment") == "Critical"
    assert suggest_priority("Payment deducted twice", "Payment") == "High"
    assert suggest_priority("Product specifications", "General") == "Low"


def test_prediction_on_new_text(artifact, complaint):
    prediction = predict_complaint(complaint["complaint_text"], artifact)
    assert prediction["category"] == "Payment"
    assert 0 <= prediction["confidence"] <= 1
    assert prediction["model_version"]


def test_unfamiliar_text_flagged(artifact):
    prediction = predict_complaint("quasar nebula xylophone astrophysics", artifact)
    assert prediction["category"] in CATEGORIES
    assert prediction["human_review"]


def test_submission_persistence_and_privacy(database, artifact, complaint):
    first = submit_complaint(complaint, "C001", artifact, database)
    second = submit_complaint(complaint, "C001", artifact, database)
    assert first["ticket_id"] != second["ticket_id"]
    assert first["status"] == "Open"
    assert get_customer_ticket(first["ticket_id"], "C001", database)["amount"] == 3500
    assert get_customer_ticket(first["ticket_id"], "C002", database) is None
    assert len(list_customer_tickets("C001", database)) == 2
    with connect(database) as db:
        assert db.execute("SELECT count(*) FROM predictions").fetchone()[0] == 2
        assert db.execute("SELECT count(*) FROM ticket_updates").fetchone()[0] == 2


def test_identity_cannot_be_spoofed(database, artifact, complaint):
    with pytest.raises(ValueError):
        submit_complaint(complaint, "C002", artifact, database)
    assert list_customer_tickets("C001", database) == []


def test_authentication(database):
    assert authenticate("demo@example.com", "test-password-123", database)["customer_id"] == "C001"
    assert authenticate("demo@example.com", "wrong", database) is None
    with connect(database) as db:
        stored = db.execute("SELECT password_hash FROM customers WHERE customer_id='C001'").fetchone()[0]
    assert "test-password" not in stored


def test_prediction_failure_does_not_create_partial_ticket(database, complaint):
    with pytest.raises(KeyError):
        submit_complaint(complaint, "C001", {}, database)
    assert list_customer_tickets("C001", database) == []
