"""Manually train/evaluate a candidate, then explicitly promote it if acceptable."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import shutil
import os
from pathlib import Path
import joblib
import pandas as pd
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix
from backend.config import ROOT, DATA_PATH, DB_PATH, MODEL_PATH, REPORT_PATH, CATEGORIES
from backend.database import connect
from training.train import build_pipeline

CANDIDATES = ROOT / "models" / "candidates"
ARCHIVE = ROOT / "models" / "archive"


def normalise(text):
    return " ".join(text.lower().split())


def train_candidate(db_path=DB_PATH, model_path=MODEL_PATH, report_path=REPORT_PATH,
                    candidates_dir=CANDIDATES, data_path=DATA_PATH, algorithm="logistic"):
    report = json.loads(report_path.read_text(encoding="utf-8"))
    artifact = joblib.load(model_path)
    digest = hashlib.sha256(data_path.read_bytes()).hexdigest()
    if report["dataset_sha256"] != digest or report["model_version"] != artifact["model_version"]:
        raise ValueError("Dataset/model/report mismatch. Re-establish the fixed benchmark before retraining.")
    data = pd.read_csv(data_path)
    held_out = data.iloc[report["test_indices"]].copy()
    baseline_train = data.drop(index=report["test_indices"])[["complaint_text", "issue_category"]].copy()
    with connect(db_path) as db:
        reviewed = pd.read_sql_query("""SELECT t.complaint_text, v.verified_category AS issue_category,
            v.verified_at FROM verified_labels v JOIN tickets t USING(ticket_id)
            WHERE v.approved_for_training=1 ORDER BY v.verified_at""", db)
    if reviewed.empty:
        raise ValueError("No approved examples. Verify ticket labels and explicitly approve them for training first.")
    reviewed["normalised"] = reviewed.complaint_text.map(normalise)
    reviewed = reviewed.drop_duplicates("normalised", keep="last")
    forbidden = set(held_out.complaint_text.map(normalise))
    excluded = int(reviewed.normalised.isin(forbidden).sum())
    reviewed = reviewed[~reviewed.normalised.isin(forbidden)]
    if reviewed.empty:
        raise ValueError("All approved examples match the held-out benchmark and were excluded to prevent leakage.")
    baseline_train = baseline_train[~baseline_train.complaint_text.map(normalise).isin(set(reviewed.normalised))]
    combined = pd.concat([baseline_train, reviewed[["complaint_text", "issue_category"]]], ignore_index=True)
    from backend.data_health import quality_report
    if not quality_report(combined)["passed"]:
        raise ValueError("Approved training data failed the quality gate. Review labels and complaint text.")
    pipeline = build_pipeline(algorithm)
    pipeline.fit(combined.complaint_text, combined.issue_category)
    predicted = pipeline.predict(held_out.complaint_text)
    baseline_predictions = artifact["pipeline"].predict(held_out.complaint_text)
    baseline_metrics = classification_report(held_out.issue_category, baseline_predictions, output_dict=True, zero_division=0)
    candidate_metrics = classification_report(held_out.issue_category, predicted, output_dict=True, zero_division=0)
    baseline_accuracy = float(accuracy_score(held_out.issue_category, baseline_predictions))
    accuracy = float(accuracy_score(held_out.issue_category, predicted))
    prefix = "reviewed-lr-" if algorithm == "logistic" else "reviewed-svm-"
    version = prefix + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    result = {**report, "model_version": version, "algorithm": algorithm, "accuracy": accuracy,
        "classification_report": candidate_metrics,
        "confusion_matrix": confusion_matrix(held_out.issue_category, predicted, labels=list(CATEGORIES)).tolist(),
        "training_rows_with_reviewed": len(combined), "reviewed_examples_used": len(reviewed),
        "held_out_matches_excluded": excluded, "baseline_model_version": artifact["model_version"],
        "baseline_accuracy": baseline_accuracy,
        "baseline_macro_f1": baseline_metrics["macro avg"]["f1-score"],
        "promotion_eligible": accuracy >= baseline_accuracy and candidate_metrics["macro avg"]["f1-score"] >= baseline_metrics["macro avg"]["f1-score"],
        "benchmark_note": "The same immutable synthetic holdout is used. It does not establish real-world improvement."}
    folder = candidates_dir / version
    folder.mkdir(parents=True, exist_ok=False)
    joblib.dump({"pipeline": pipeline, "model_version": version, "dataset_sha256": digest}, folder / "classifier.joblib")
    (folder / "evaluation.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    return result


def promote(version, model_path=MODEL_PATH, report_path=REPORT_PATH, candidates_dir=CANDIDATES,
            archive_dir=ARCHIVE, data_path=DATA_PATH):
    # Version is a directory name, never an arbitrary path supplied by a caller.
    if not version.startswith(("reviewed-lr-", "reviewed-svm-")) or Path(version).name != version or "/" in version or "\\" in version:
        raise ValueError("Choose a candidate version created by this script.")
    folder = candidates_dir / version
    candidate_report = json.loads((folder / "evaluation.json").read_text(encoding="utf-8"))
    active = joblib.load(model_path)
    candidate = joblib.load(folder / "classifier.joblib")
    active_report = json.loads(report_path.read_text(encoding="utf-8"))
    if candidate_report["test_indices"] != active_report["test_indices"]:
        raise ValueError("Candidate benchmark differs from the active fixed holdout.")
    if candidate["model_version"] != candidate_report["model_version"]:
        raise ValueError("Candidate artifact/report version mismatch.")
    if candidate_report["baseline_model_version"] != active["model_version"]:
        raise ValueError("The active model changed. Train and evaluate a fresh candidate.")
    digest = hashlib.sha256(data_path.read_bytes()).hexdigest()
    if candidate_report["dataset_sha256"] != digest or candidate["dataset_sha256"] != digest:
        raise ValueError("Dataset changed after candidate evaluation.")
    # Recompute rather than trusting a manually edited eligible flag.
    data = pd.read_csv(data_path).iloc[candidate_report["test_indices"]]
    baseline_pred = active["pipeline"].predict(data.complaint_text)
    new_pred = candidate["pipeline"].predict(data.complaint_text)
    baseline_f1 = classification_report(data.issue_category, baseline_pred, output_dict=True, zero_division=0)["macro avg"]["f1-score"]
    candidate_f1 = classification_report(data.issue_category, new_pred, output_dict=True, zero_division=0)["macro avg"]["f1-score"]
    if accuracy_score(data.issue_category,new_pred) < accuracy_score(data.issue_category,baseline_pred) or candidate_f1 < baseline_f1:
        raise ValueError("Candidate regressed on the fixed holdout. Promotion refused.")
    from training.registry import activate
    activate(folder/"classifier.joblib", folder/"evaluation.json", "promotion", "Candidate passed fixed-holdout accuracy and macro F1 gates",
             model_path, report_path, archive_dir, data_path)
    return candidate_report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--promote", metavar="VERSION", help="Explicitly adopt a previously evaluated eligible candidate")
    parser.add_argument("--algorithm", choices=["logistic", "linear_svm"], default="logistic")
    args = parser.parse_args()
    try:
        result = promote(args.promote) if args.promote else train_candidate(algorithm=args.algorithm)
        print(json.dumps({key: result[key] for key in ("model_version", "accuracy", "reviewed_examples_used", "promotion_eligible")}, indent=2))
        if not args.promote:
            print("Active model unchanged. Review the candidate report before explicitly promoting its version.")
    except (ValueError, OSError) as error:
        raise SystemExit(str(error))
