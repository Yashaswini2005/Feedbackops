import json
from functools import partial
import pytest
from pydantic import ValidationError
from backend import genai, genai_service
from backend.auth import create_account
from backend.database import connect, get_customer_ticket
from backend.customer_workflow import get_customer_history
from backend.tickets import submit_complaint


DETAILS = '{"issue":"Payment deducted but order failed","amount":3500,"order_status":"failed"}'
DRAFT = "We are sorry about the payment difficulty you described. Our support team will review your complaint and provide an update."


class FakeGenerator:
    """Only a test double; production uses the local Transformer model."""
    def __init__(self, extraction=DETAILS, response=DRAFT):
        self.extraction, self.response = extraction, response

    def __call__(self, instruction, complaint, max_new_tokens):
        return self.extraction if max_new_tokens == 140 else self.response


@pytest.fixture
def staff(database):
    create_account("GENAI-STAFF", "Draft Reviewer", "drafts@example.com", "draft-review-pass", "support", database)
    return "GENAI-STAFF"


@pytest.fixture
def ai_ticket(database, artifact, complaint):
    return submit_complaint(complaint, "C001", artifact, database)["ticket_id"]


def test_extraction_valid_json():
    details = genai.validate_extraction(DETAILS, "My payment of INR 3,500 was deducted but order failed.")
    assert details.amount == 3500
    assert details.order_status == "failed"


@pytest.mark.parametrize("raw", ["not JSON", '{"issue":"test"}',
    '{"issue":"Payment failed","amount":-3,"order_status":null}',
    '{"issue":"Payment failed","amount":null,"order_status":null,"extra":"bad"}'])
def test_extraction_invalid_output(raw):
    with pytest.raises(ValidationError):
        genai.validate_extraction(raw, "My payment failed.")


def test_invented_amount_is_rejected():
    with pytest.raises(ValueError, match="does not appear"):
        genai.validate_extraction(DETAILS, "My payment was deducted twice.")


@pytest.mark.parametrize("text", [
    "Your refund has been completed and the funds will arrive soon.",
    "We have approved a replacement for your damaged product.",
    "Please share your password so that we can review this account.",
    "Our support team will resolve the problem within 24 hours.",
    "I have reviewed your complaint and checked the transaction details.",
])
def test_unsupported_generated_claims_rejected(text):
    with pytest.raises(genai.UnsafeDraft):
        genai.validate_response(text)


def test_both_tasks_succeed_and_prompt_versions_are_recorded():
    result = genai.analyse_complaint("Payment of 3500 was deducted but order failed.", generator=FakeGenerator())
    assert result["extraction_status"] == result["response_status"] == "success"
    assert result["generated_draft"] == DRAFT
    assert len(result["prompt_sha256"]) == 64
    assert genai.read_prompts("v1")[2] != genai.read_prompts("v2")[2]


def test_invalid_json_does_not_discard_valid_response():
    result = genai.analyse_complaint("My payment failed.", generator=FakeGenerator(extraction="bad json"))
    assert result["extraction_status"] == "invalid_json"
    assert result["response_status"] == "success"
    assert result["raw_extraction"] == "bad json"


def test_unsafe_draft_not_accepted():
    result = genai.analyse_complaint("Payment of 3500 failed.",
        generator=FakeGenerator(response="Your refund has been completed successfully for this order."))
    assert result["response_status"] == "rejected"
    assert result["generated_draft"] is None
    assert result["extraction_status"] == "success"


def test_model_failure_does_not_prevent_ticket_creation(database, ai_ticket, staff):
    assert get_customer_ticket(ai_ticket, "C001", database)["status"] == "Open"
    attempts = genai_service.list_generations(ai_ticket, staff, database)
    assert len(attempts) == 1
    assert attempts[0]["extraction_status"] == "unavailable"
    assert attempts[0]["response_status"] == "unavailable"
    assert attempts[0]["error_message"]


def test_generate_edit_and_publish_are_separate(database, ai_ticket, staff, monkeypatch):
    monkeypatch.setattr(genai, "get_generator", lambda: FakeGenerator(extraction='{"issue":"Double payment deducted","amount":null,"order_status":null}'))
    generation = genai_service.run_ticket_genai(ai_ticket, staff, database, "v1")
    result = genai_service.list_generations(ai_ticket, staff, database)[0]
    assert result["prompt_version"] == "v1" and result["generated_draft"] == DRAFT
    assert len(get_customer_history(ai_ticket, "C001", database)) == 1
    edited = "We are sorry about the double debit. Our payment support team will review the order reference you provided."
    genai_service.save_response_draft(generation, staff, edited, path=database)
    saved = genai_service.list_generations(ai_ticket, staff, database)[0]
    assert saved["generated_draft"] == DRAFT and saved["edited_draft"] == edited
    with pytest.raises(ValueError, match="Confirm"):
        genai_service.publish_response(generation, staff, saved["edited_at"], path=database)
    assert len(get_customer_history(ai_ticket, "C001", database)) == 1
    genai_service.publish_response(generation, staff, saved["edited_at"], True, database)
    assert edited in get_customer_history(ai_ticket, "C001", database)[-1]["note"]
    assert get_customer_ticket(ai_ticket, "C001", database)["status"] == "Open"
    with pytest.raises(ValueError, match="already"):
        genai_service.publish_response(generation, staff, saved["edited_at"], True, database)


def test_customer_cannot_regenerate_or_publish(database, ai_ticket, staff):
    generation = genai_service.list_generations(ai_ticket, staff, database)[0]["generation_id"]
    with pytest.raises(PermissionError):
        genai_service.run_ticket_genai(ai_ticket, "C001", database)
    with pytest.raises(PermissionError):
        genai_service.save_response_draft(generation, "C001", DRAFT, path=database)
    with pytest.raises(PermissionError):
        genai_service.publish_response(generation, "C002", None, True, database)
    with pytest.raises(PermissionError):
        genai_service.list_generations(ai_ticket, "C001", database)


def test_manual_response_is_explicitly_labelled(database, ai_ticket, staff):
    generation = genai_service.create_manual_draft(ai_ticket, staff, database)
    result = genai_service.list_generations(ai_ticket, staff, database)[0]
    assert result["model_id"] == "manual"
    assert result["response_status"] == "not_requested"
    genai_service.save_response_draft(generation, staff, DRAFT, path=database)
    saved = genai_service.list_generations(ai_ticket, staff, database)[0]
    with pytest.raises(ValueError, match="changed"):
        genai_service.publish_response(generation, staff, "stale revision", True, database)
    genai_service.publish_response(generation, staff, saved["edited_at"], True, database)
    assert len(get_customer_history(ai_ticket, "C001", database)) == 2


def test_runtime_exception_is_persisted(database, artifact, complaint, monkeypatch, staff):
    def broken(*args, **kwargs):
        raise RuntimeError("Simulated inference crash in a unit test")
    monkeypatch.setattr(genai, "analyse_complaint", broken)
    ticket = submit_complaint(complaint, "C001", artifact, database)
    result = genai_service.list_generations(ticket["ticket_id"], staff, database)[0]
    assert result["response_status"] == "failed"
    assert "RuntimeError" in result["error_message"]
    assert get_customer_ticket(ticket["ticket_id"], "C001", database)


def test_edit_cannot_bypass_publication_claim_check(database, ai_ticket, staff):
    generation = genai_service.create_manual_draft(ai_ticket, staff, database)
    genai_service.save_response_draft(generation, staff,
        "Your refund has been completed successfully for the order.", path=database)
    result = genai_service.list_generations(ai_ticket, staff, database)[0]
    with pytest.raises(genai.UnsafeDraft):
        genai_service.publish_response(generation, staff, result["edited_at"], True, database)
    assert len(get_customer_history(ai_ticket, "C001", database)) == 1
