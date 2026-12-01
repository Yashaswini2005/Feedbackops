"""Regression checks for context privacy, policy approval and the new adapter."""
import json
import pytest
from backend import genai, genai_service, ollama_client
from backend.auth import create_account
from backend.database import connect
from backend.rag import retrieve, redact
from backend.tickets import submit_complaint
from tests.test_genai import FakeGenerator, DRAFT
from training.train import build_pipeline


def test_policy_drafts_excluded_and_sources_versioned(tmp_path):
    (tmp_path / "draft.md").write_text("Refunds are guaranteed within two days. " * 4)
    assert retrieve("refund payment", tmp_path) == []
    (tmp_path / "approved.md").write_text("<!-- feedbackops:approved -->\n\nPayment complaints need a checked order reference. Staff review duplicate payment reports before a refund decision.")
    result = retrieve("duplicate payment", tmp_path)
    assert len(result) == 1 and len(result[0]["sha256"]) == 64
    assert result[0]["source"].startswith("approved.md")


def test_grounding_and_secret_redaction():
    assert "secret123" not in redact("password: secret123")
    assert "person@example.com" not in redact("person@example.com")
    with pytest.raises(genai.UnsafeDraft):
        genai.validate_grounding("Your refund amount is 9999.", "Payment of 100 failed.", {})
    with pytest.raises(genai.UnsafeDraft):
        genai.validate_grounding("Use https://invented.example", "Order failed", {})
    with pytest.raises(genai.UnsafeDraft):
        genai.validate_grounding("We will review order INVENTED-ABC.", "Order failed", {})


def test_adapter_uses_schema_local_identity_and_bounded_output(monkeypatch):
    calls = []
    def request(endpoint, payload=None, timeout=5):
        if endpoint == "tags":
            return {"models": [{"name": ollama_client.GENAI_MODEL_ID, "digest": "digest-123"}]}
        calls.append(payload)
        return {"done": True, "done_reason": "stop", "message": {"content": "{}"}}
    monkeypatch.setattr(ollama_client, "request_json", request)
    generator = ollama_client.OllamaGenerator()
    assert generator("extract", "complaint", 140) == "{}"
    assert calls[0]["format"]["additionalProperties"] is False
    assert calls[0]["think"] is False and calls[0]["stream"] is False
    assert generator.revision == "digest-123"


def test_context_is_ticket_scoped_and_stale_publication_is_blocked(database, artifact, complaint, monkeypatch):
    create_account("NEW-S", "Staff", "newstaff@example.com", "staff-password-123", "support", database)
    ticket = submit_complaint(complaint, "C001", artifact, database)["ticket_id"]
    with connect(database) as db:
        db.execute("INSERT INTO ticket_updates(ticket_id,status,note,created_at,visibility) VALUES (?,'Open','PRIVATE INTERNAL NOTE','now','internal')", (ticket,))
    monkeypatch.setattr(genai, "get_generator", lambda: FakeGenerator(extraction='{"issue":"Double debit reported","amount":null,"order_status":null}'))
    generation = genai_service.run_ticket_genai(ticket, "NEW-S", database)
    evidence = genai_service.generation_evidence(generation, "NEW-S", database)
    assert "PRIVATE INTERNAL NOTE" not in evidence["context_json"]
    assert json.loads(evidence["context_json"])["order_reference"] == complaint["order_id"]
    genai_service.save_response_draft(generation, "NEW-S", DRAFT, path=database)
    edited = genai_service.list_generations(ticket, "NEW-S", database)[0]["edited_at"]
    with connect(database) as db:
        db.execute("INSERT INTO ticket_updates(ticket_id,status,note,created_at,visibility) VALUES (?,'Open','Additional customer information','now','public')", (ticket,))
    with pytest.raises(ValueError, match="conversation changed"):
        genai_service.publish_response(generation, "NEW-S", edited, True, database)


def test_calibrated_svm_supports_existing_prediction_contract():
    from backend.classifier import predict_complaint
    texts = ["payment deducted twice " + str(i) for i in range(6)] + ["parcel missing delivery " + str(i) for i in range(6)]
    pipeline = build_pipeline("linear_svm").fit(texts, ["Payment"] * 6 + ["Delivery"] * 6)
    result = predict_complaint("payment deducted twice", {"pipeline": pipeline, "model_version": "test"})
    assert result["category"] == "Payment" and 0 <= result["confidence"] <= 1


def test_bounded_correction_retains_rejected_and_valid_outputs():
    class RepairingGenerator(FakeGenerator):
        def __call__(self, instruction, complaint, tokens):
            if tokens == 140:
                return '{"issue":"Duplicate debit reported","amount":null,"order_status":null}'
            return "We understand the duplicate debit. Please provide your order reference so our support team can investigate the issue."

        def repair(self, instruction, complaint, previous_output, feedback, tokens):
            assert "already supplied" in feedback
            return "We understand the duplicate debit. Our payment support team will review the reported charges using the order reference already supplied and share the next update through this ticket."

    result = genai.analyse_complaint("The payment was deducted twice.",
        generator=RepairingGenerator(), context={"order_reference": "REAL-TEST"})
    assert result["response_status"] == "success"
    trace = json.loads(result["validation_trace"])
    assert [row["validation"] for row in trace if row["task"] == "response"] == ["rejected", "passed"]


def test_staff_revision_is_recorded_without_overwriting_original(database, artifact, complaint, monkeypatch):
    create_account("REV-S", "Staff", "revision@example.com", "staff-password-123", "support", database)
    ticket = submit_complaint(complaint, "C001", artifact, database)["ticket_id"]
    original = genai_service.list_generations(ticket, "REV-S", database)[0]["generation_id"]
    monkeypatch.setattr(genai, "get_generator", lambda: FakeGenerator(extraction='{"issue":"Payment deducted twice","amount":null,"order_status":null}'))
    revision = genai_service.run_ticket_genai(ticket, "REV-S", database,
        revision_request="Make the next step clearer", source_generation_id=original)
    evidence = genai_service.generation_evidence(revision, "REV-S", database)
    assert json.loads(evidence["context_json"])["staff_revision_request"] == "Make the next step clearer"
    assert len(genai_service.list_generations(ticket, "REV-S", database)) == 2
    with pytest.raises(PermissionError):
        genai_service.run_ticket_genai(ticket, "C001", database,
            revision_request="Rewrite it", source_generation_id=revision)


def test_svm_candidate_can_be_promoted_and_rolled_back(database, artifact, complaint, tmp_path):
    from backend.support import verify_ticket_label
    from training.train import train
    from training.retrain import train_candidate, promote
    from training.registry import rollback, digest
    create_account("SVM-S", "Staff", "svm@example.com", "staff-password-123", "support", database)
    ticket = submit_complaint(complaint, "C001", artifact, database)["ticket_id"]
    verify_ticket_label(ticket, "SVM-S", True, database)
    model, report = tmp_path / "classifier.joblib", tmp_path / "evaluation.json"
    baseline = train(model_path=model, report_path=report)
    previous = digest(model), digest(report)
    candidates, archive = tmp_path / "candidates", tmp_path / "archive"
    candidate = train_candidate(database, model, report, candidates, algorithm="linear_svm")
    assert candidate["model_version"].startswith("reviewed-svm-")
    promote(candidate["model_version"], model, report, candidates, archive)
    rollback(baseline["model_version"], "Restore the baseline after SVM integration test", model, report, archive)
    assert (digest(model), digest(report)) == previous
