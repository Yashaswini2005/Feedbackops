from functools import partial
import json
from pathlib import Path
import joblib
import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest
from backend.config import ROOT, DATA_PATH
from backend.data_health import quality_report, dataset_quality, drift_report, js_divergence, recent_complaints
from backend.auth import create_account
from training.train import train
from training.registry import rollback, archive_active, activate, history, digest, recover
from scripts.export_github import export


def test_quality_detects_bad_rows_and_normalised_duplicates():
    frame = pd.read_csv(DATA_PATH)
    assert quality_report(frame)["passed"]
    frame.loc[1, "complaint_text"] = "  " + frame.loc[0, "complaint_text"].upper() + "  "
    frame.loc[2, "complaint_text"] = None
    frame.loc[3, "issue_category"] = "Unsupported"
    report = quality_report(frame)
    assert not report["passed"]
    assert report["invalid_text"] == report["invalid_labels"] == report["duplicate_text"] == 1
    assert {row["csv_row"] for row in report["issues"]} == {3,4,5}


def test_quality_empty_missing_columns_and_missing_classes():
    assert not quality_report(pd.DataFrame())["passed"]
    assert "issue_category" in quality_report(pd.DataFrame({"complaint_text":["A sufficiently long complaint"]}))["missing_columns"]
    assert quality_report(pd.DataFrame({"complaint_text":["A sufficiently long complaint"],"issue_category":["Payment"]}))["missing_categories"]


def test_quality_gate_prevents_model_replacement(tmp_path):
    bad = tmp_path/"bad.csv"
    pd.DataFrame({"complaint_text":["short"],"issue_category":["Payment"]}).to_csv(bad,index=False)
    with pytest.raises(ValueError, match="quality gate"):
        train(bad, tmp_path/"model.joblib", tmp_path/"report.json")
    assert not (tmp_path/"model.joblib").exists()


def test_drift_comparison_and_small_samples(artifact):
    baseline = pd.read_csv(DATA_PATH).complaint_text.tolist()
    same = drift_report(baseline, baseline, artifact)
    assert same["status"] == "No threshold crossed"
    assert same["js_divergence"] == 0
    assert same["unknown_word_increase_pp"] == 0
    assert drift_report(baseline, baseline[:5], artifact)["status"] == "Not enough data"
    assert drift_report(baseline, [], artifact)["js_divergence"] is None
    changed = pd.read_csv(ROOT/"data"/"demo"/"drift_changed.csv").complaint_text.tolist()
    assert drift_report(baseline, changed, artifact)["status"] == "Review suggested"
    assert js_divergence({"a":1},{"b":1}) == 1


def test_recent_drift_data_is_support_only(database):
    with pytest.raises(PermissionError): recent_complaints("C001",30,database)
    create_account("HEALTH-S", "Health Agent", "health@example.com", "health-password-123", "support", database)
    assert recent_complaints("HEALTH-S",30,database).empty
    with pytest.raises(ValueError): recent_complaints("HEALTH-S",999,database)


@pytest.fixture
def model_pair(tmp_path):
    model, report = tmp_path/"classifier.joblib", tmp_path/"evaluation.json"
    original = train(model_path=model,report_path=report)
    source_model, source_report = tmp_path/"new.joblib", tmp_path/"new.json"
    artifact = joblib.load(model)
    artifact["model_version"] = "reviewed-lr-test"
    updated = {**original,"model_version":"reviewed-lr-test", "baseline_model_version":original["model_version"]}
    joblib.dump(artifact,source_model)
    source_report.write_text(json.dumps(updated),encoding="utf-8")
    return model, report, source_model, source_report, original


def test_activation_and_rollback_preserve_pair_and_events(model_pair):
    model, report, source_model, source_report, original = model_pair
    original_hash = digest(model)
    activate(source_model,source_report,"promotion","Reviewed for test",model,report)
    assert joblib.load(model)["model_version"] == "reviewed-lr-test"
    rollback(original["model_version"],"Restore previous test baseline",model,report)
    assert digest(model) == original_hash
    assert json.loads(report.read_text())["model_version"] == original["model_version"]
    records = history(model,report)
    assert [event["action"] for event in records["events"]] == ["promotion","rollback"]
    assert not records["activation_pending"]


def test_rollback_refuses_tampered_archive_or_invalid_version(model_pair):
    model, report, source_model, source_report, original = model_pair
    activate(source_model,source_report,"promotion","Reviewed for test",model,report)
    active_hash = digest(model)
    archived = model.parent/"archive"/original["model_version"]/"evaluation.json"
    archived.write_text("{}",encoding="utf-8")
    with pytest.raises(ValueError,match="checksum"):
        rollback(original["model_version"],"Restore previous baseline",model,report)
    with pytest.raises(ValueError): rollback("../outside","Restore previous baseline",model,report)
    assert digest(model) == active_hash


def test_activation_refuses_different_benchmark_or_blank_reason(model_pair):
    model, report, source_model, source_report, original = model_pair
    with pytest.raises(ValueError,match="reason"):
        activate(source_model,source_report,"promotion","",model,report)
    item = json.loads(source_report.read_text())
    item["test_indices"] = list(reversed(item["test_indices"]))
    source_report.write_text(json.dumps(item))
    with pytest.raises(ValueError,match="holdout"):
        activate(source_model,source_report,"promotion","Reviewed for test",model,report)
    assert joblib.load(model)["model_version"] == original["model_version"]


def test_failed_second_file_switch_restores_both_files(model_pair, monkeypatch):
    import training.registry as registry
    model, report, source_model, source_report, original = model_pair
    before = (digest(model),digest(report))
    original_replace = registry.os.replace
    failed = False
    def fail_once(source,destination):
        nonlocal failed
        if Path(destination) == report and not failed:
            failed = True
            raise OSError("Simulated report switch failure")
        return original_replace(source,destination)
    monkeypatch.setattr(registry.os,"replace",fail_once)
    with pytest.raises(OSError,match="switch failure"):
        activate(source_model,source_report,"promotion","Reviewed for test",model,report)
    assert (digest(model),digest(report)) == before
    assert not history(model,report)["events"]


def test_source_export_excludes_local_data_and_rejects_overwrite(tmp_path):
    output = export(tmp_path/"export")
    assert (output/".github"/"workflows"/"ci.yml").is_file()
    assert (output/"backend"/"data_health.py").exists()
    assert not list(output.rglob("*.db"))
    assert not list(output.rglob("*.joblib"))
    assert not (output/".venv").exists()
    assert not (output/"submission").exists()
    with pytest.raises(ValueError,match="already exists"): export(output)
    with pytest.raises(ValueError): export(ROOT/"nested-export")


def test_interrupted_activation_can_restore_previous_snapshot(model_pair):
    model, report, source_model, source_report, original = model_pair
    before = (digest(model), digest(report))
    archive_active(model, report, model.parent/"archive", DATA_PATH)
    (model.parent/"model_activation_pending.json").write_text(json.dumps({"from_version":original["model_version"],"to_version":"reviewed-lr-test"}))
    report.write_text("corrupt partial switch")
    with pytest.raises(ValueError,match="interrupted"):
        activate(source_model,source_report,"promotion","Reviewed for test",model,report)
    recover("Recover the interrupted demonstration",model,report)
    assert (digest(model),digest(report)) == before
    assert history(model,report)["events"][-1]["action"] == "recovery"


def test_mlops_page_ui_and_customer_navigation(database, monkeypatch):
    from tests.test_phase4_app import isolate, item
    from backend import data_health
    import ui.mlops
    create_account("UI-HEALTH", "Health Agent", "ui-health@example.com", "health-password-123", "support", database)
    isolate(monkeypatch,database)
    monkeypatch.setattr(ui.mlops,"recent_complaints",partial(data_health.recent_complaints,path=database))
    app = AppTest.from_file(str(ROOT/"app.py"),default_timeout=30).run()
    item(app.segmented_control,"Account type").set_value("Support staff").run()
    item(app.text_input,"Account email").set_value("ui-health@example.com")
    item(app.text_input,"Password").set_value("health-password-123")
    item(app.button,"Sign in").click().run()
    item(app.radio,"Navigation").set_value("MLOps Control Center").run()
    assert not app.exception
    assert item(app.metric,"Rows checked").value == "750"
    assert item(app.metric,"Valid recent complaints").value == "0"
    item(app.radio,"Data to inspect").set_value("Practice dataset with errors").run()
    assert any("Training blocked" in message.value for message in app.error)
    item(app.radio,"Complaint batch").set_value("Practice batch with changed language").run()
    assert any("Review suggested" in message.value for message in app.warning)
    item(app.button,"Sign out").click().run()
    item(app.text_input,"Account email").set_value("demo@example.com")
    item(app.text_input,"Password").set_value("test-password-123")
    item(app.button,"Sign in").click().run()
    assert "MLOps Control Center" not in app.radio[0].options
