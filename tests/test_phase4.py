import json
import pandas as pd
import pytest
from backend.auth import create_account, register_customer, authenticate, change_password
from backend.database import connect, get_customer_ticket
from backend.tickets import submit_complaint
from backend.support import verify_ticket_label, update_ticket, get_support_ticket
from backend.customer_workflow import add_customer_reply
from backend.monitoring import monitoring_snapshot, sla_table
from training.prompt_regression import score_case, summarise, recommendation, run
from training.retrain import train_candidate, promote
from training.train import train
from backend.config import DATA_PATH


@pytest.fixture
def staff(database):
    create_account("S4", "Phase Four Agent", "phase4@example.com", "phase-four-pass", "support", database)
    return "S4"


@pytest.fixture
def ticket(database, artifact, complaint):
    return submit_complaint(complaint, "C001", artifact, database)["ticket_id"]


def test_registration_role_and_unique_id(database):
    account = register_customer("New Customer", "new@example.com", "new-account-pass", "new-account-pass", database)
    assert account["role"] == "customer" and account["customer_id"].startswith("CUS-")
    with pytest.raises(ValueError, match="already"):
        register_customer("Another", "new@example.com", "new-account-pass", "new-account-pass", database)
    with pytest.raises(ValueError, match="match"):
        register_customer("Another", "another@example.com", "new-account-pass", "different", database)


def test_password_change_verifies_old_password(database):
    with pytest.raises(ValueError):
        change_password("C001", "wrong", "new-password-123", "new-password-123", database)
    change_password("C001", "test-password-123", "new-password-123", "new-password-123", database)
    assert authenticate("demo@example.com", "test-password-123", database) is None
    assert authenticate("demo@example.com", "new-password-123", database)


def test_empty_monitoring_has_no_invented_accuracy(database, staff):
    result = monitoring_snapshot(staff, database)
    assert result["total_predictions"] == result["total_tickets"] == 0
    assert result["live_accuracy"] is result["correction_rate"] is None
    assert result["average_generation_ms"] is result["customer_satisfaction"] is None
    with pytest.raises(PermissionError):
        monitoring_snapshot("C001", database)


def test_verified_metrics_and_training_approval(database, staff, ticket):
    assert monitoring_snapshot(staff, database)["live_accuracy"] is None
    verify_ticket_label(ticket, staff, True, database)
    measured = monitoring_snapshot(staff, database)
    assert measured["live_accuracy"] == 100 and measured["verified_count"] == 1
    assert measured["genai_requests"] == 1 and measured["genai_failures"] == 1
    assert measured["labels"].iloc[0].approved_for_training == 1
    with pytest.raises(PermissionError):
        verify_ticket_label(ticket, "C001", True, database)
    details = get_support_ticket(ticket, staff, database)
    update_ticket(ticket, staff, {"category":"Refund", "priority":"High", "assigned_team":"Refund Support", "status":"Under Review"},
                  max(item["update_id"] for item in details["history"]), database)
    changed = monitoring_snapshot(staff, database)
    assert changed["live_accuracy"] == 0 and changed["correction_rate"] == 100
    assert changed["labels"].iloc[0].approved_for_training == 0


def test_customer_reply_privacy_and_awaiting_transition(database, staff, ticket):
    details = get_support_ticket(ticket, staff, database)
    fields = {key: details[key] for key in ("category","priority","assigned_team")}
    update_ticket(ticket, staff, {**fields,"status":"Under Review"},max(row["update_id"] for row in details["history"]), database)
    details = get_support_ticket(ticket, staff, database)
    update_ticket(ticket, staff, {**fields,"status":"Awaiting Customer"},max(row["update_id"] for row in details["history"]), database)
    with pytest.raises(PermissionError):
        add_customer_reply(ticket, "C002", "Please review the details.", database)
    add_customer_reply(ticket, "C001", "Here is the requested order reference.", database)
    assert get_customer_ticket(ticket, "C001", database)["status"] == "Under Review"


def test_sla_uses_real_elapsed_time():
    frame = pd.DataFrame([{"priority":"High","created_at":"2026-01-01T10:00:00+00:00","resolved_at":"2026-01-01T15:00:00+00:00"}])
    result = sla_table(frame)
    assert result.iloc[0].target_minutes == 240 and result.iloc[0].sla_state == "Over target"


def test_prompt_scoring_and_regression_policy():
    case = {"amount":3500,"order_status":"failed","issue_terms":[["payment"],["failed"]]}
    result = {"raw_extraction":'{"issue":"Payment failed","amount":3500,"order_status":"failed"}',
              "raw_response":"Our support team will review the payment complaint and provide an update.","response_status":"success"}
    score = score_case(case,result)
    assert score["field_accuracy"] == 1 and score["response_complete"]
    summary = {"v1":{"examples":30,"schema_valid":1,"field_accuracy":.9,"response_complete":1,"unsupported_claim":0},
               "v2":{"examples":30,"schema_valid":.8,"field_accuracy":.9,"response_complete":1,"unsupported_claim":0}}
    assert recommendation(summary).startswith("Review required")
    summary["v2"] = dict(summary["v1"])
    assert recommendation(summary).startswith("Eligible")
    summary["v2"]["available_examples"] = 0
    assert "unavailable" in recommendation(summary)


def test_prompt_runner_versions_and_resume(tmp_path):
    cases = tmp_path / "cases.json"
    cases.write_text(json.dumps([{"id":"ONE","complaint":"Payment failed.","amount":None,"order_status":None,"issue_terms":[["payment"]]}]))
    calls=[]
    def analyser(text,version):
        calls.append(version)
        return {"prompt_version":version,"response_status":"success","raw_extraction":'{"issue":"Payment failed","amount":null,"order_status":null}',
                "raw_response":"Our support team will review your payment complaint and provide an update."}
    output=tmp_path/"results.json"
    result=run(cases,output,analyser)
    assert result["complete"] and calls == ["v1","v2"]
    run(cases,output,analyser)
    assert len(calls)==2


def test_prompt_resume_preserves_and_repeats_suspended_call(tmp_path):
    cases=tmp_path/"cases.json"
    cases.write_text(json.dumps([{"id":"ONE","complaint":"Payment failed.","amount":None,"order_status":None,"issue_terms":[["payment"]]}]))
    calls=[]
    def analyser(text,version):
        calls.append(version)
        return {"prompt_version":version,"response_status":"success","generation_ms":10,
            "raw_extraction":'{"issue":"Payment failed","amount":null,"order_status":null}',
            "raw_response":"Our support team will review your payment complaint and provide an update."}
    output=tmp_path/"results.json"
    first=run(cases,output,analyser)
    first["rows"][0]["generation_ms"]=400000
    output.write_text(json.dumps(first))
    result=run(cases,output,analyser)
    assert calls==["v1","v2","v1"]
    assert result["complete"] and len(result["rows"])==2
    assert (tmp_path/"results_interrupted.json").exists()


def test_retraining_requires_approval_and_preserves_holdout(database, staff, ticket, tmp_path):
    model=tmp_path/"active.joblib"
    report=tmp_path/"active.json"
    original=train(model_path=model,report_path=report)
    candidates=tmp_path/"candidates"
    with pytest.raises(ValueError,match="No approved"):
        train_candidate(database,model,report,candidates)
    verify_ticket_label(ticket,staff,True,database)
    candidate=train_candidate(database,model,report,candidates)
    assert candidate["test_indices"]==original["test_indices"]
    assert candidate["reviewed_examples_used"]==1
    assert json.loads(report.read_text())["model_version"]==original["model_version"]
    assert candidate["promotion_eligible"]
    promote(candidate["model_version"],model,report,candidates,tmp_path/"archive")
    assert json.loads(report.read_text())["model_version"]==candidate["model_version"]
    assert (tmp_path/"archive"/original["model_version"]/"classifier.joblib").exists()


def test_retraining_excludes_approved_holdout_text(database, staff, artifact, complaint, tmp_path):
    model=tmp_path/"active.joblib"
    report=tmp_path/"active.json"
    original=train(model_path=model,report_path=report)
    frame=pd.read_csv(DATA_PATH)
    held_out=frame.iloc[original["test_indices"][0]]
    complaint["complaint_text"]=held_out.complaint_text
    ticket=submit_complaint(complaint,"C001",artifact,database)["ticket_id"]
    verify_ticket_label(ticket,staff,True,database)
    with pytest.raises(ValueError,match="excluded"):
        train_candidate(database,model,report,tmp_path/"candidates")
