"""Compare algorithms using training-only CV and the existing immutable holdout."""
import hashlib
import json
from time import perf_counter
from datetime import datetime, timezone

import pandas as pd
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix
from sklearn.model_selection import StratifiedKFold, cross_validate
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from backend.config import DATA_PATH, REPORT_PATH, ROOT, CATEGORIES
from backend.data_health import dataset_quality
from training.train import build_pipeline


def compare(data_path=DATA_PATH, report_path=REPORT_PATH, output=None):
    if not dataset_quality(data_path)["passed"]:
        raise ValueError("Fix the data quality report before comparison.")
    baseline = json.loads(report_path.read_text(encoding="utf-8"))
    digest = hashlib.sha256(data_path.read_bytes()).hexdigest()
    if digest != baseline["dataset_sha256"]:
        raise ValueError("The dataset differs from the active model's benchmark.")
    data = pd.read_csv(data_path)
    test = data.iloc[baseline["test_indices"]]
    training = data.drop(index=baseline["test_indices"])
    diagnostic = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), max_features=20000)
    train_vectors = diagnostic.fit_transform(training.complaint_text)
    nearest_similarity = cosine_similarity(diagnostic.transform(test.complaint_text), train_vectors).max(axis=1)
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    results = []
    for algorithm in ("logistic", "linear_svm"):
        pipeline = build_pipeline(algorithm)
        scores = cross_validate(pipeline, training.complaint_text, training.issue_category,
            cv=cv, scoring={"accuracy": "accuracy", "macro_f1": "f1_macro"}, n_jobs=1)
        started = perf_counter()
        pipeline.fit(training.complaint_text, training.issue_category)
        fit_ms = (perf_counter() - started) * 1000
        started = perf_counter()
        predicted = pipeline.predict(test.complaint_text)
        report = classification_report(test.issue_category, predicted, output_dict=True, zero_division=0)
        results.append({"algorithm": algorithm, "cv_accuracy": float(scores["test_accuracy"].mean()),
            "cv_macro_f1": float(scores["test_macro_f1"].mean()),
            "cv_macro_f1_std": float(scores["test_macro_f1"].std()),
            "holdout_accuracy": float(accuracy_score(test.issue_category, predicted)),
            "holdout_macro_f1": report["macro avg"]["f1-score"], "fit_ms": fit_ms,
            "prediction_ms_per_row": (perf_counter() - started) * 1000 / len(test),
            "classification_report": report,
            "confusion_matrix": confusion_matrix(test.issue_category, predicted, labels=list(CATEGORIES)).tolist()})
    result = {"created_at": datetime.now(timezone.utc).isoformat(), "dataset_sha256": digest,
        "baseline_model_version": baseline["model_version"], "train_rows": len(training),
        "test_rows": len(test), "cv_folds": 5, "results": results,
        "near_duplicate_diagnostic": {"threshold": 0.85,
            "holdout_rows_above_threshold": int((nearest_similarity >= 0.85).sum()),
            "holdout_rows": len(test),
            "meaning": "Character similarity to the closest training text. This flags template overlap for review and is not proof of exact duplication."},
        "selection_rule": "Review training-only CV macro F1 before choosing a reviewed candidate algorithm. Holdout is evaluation evidence, not a tuning dataset.",
        "limitation": "The dataset is synthetic and template overlap can inflate both CV and holdout results. Collect independently reviewed real complaints before claiming generalisation."}
    output = output or ROOT / "reports" / "model_comparison.json"
    temporary = output.with_suffix(".tmp")
    temporary.write_text(json.dumps(result, indent=2), encoding="utf-8")
    temporary.replace(output)
    return result


if __name__ == "__main__":
    for result in compare()["results"]:
        print(result["algorithm"], "CV macro F1", round(result["cv_macro_f1"], 4),
              "holdout accuracy", round(result["holdout_accuracy"], 4))
