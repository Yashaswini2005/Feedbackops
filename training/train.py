import hashlib
import json
from datetime import datetime, timezone
import joblib
import pandas as pd
import sklearn
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.calibration import CalibratedClassifierCV
from sklearn.svm import LinearSVC
from backend.config import DATA_PATH, MODEL_PATH, REPORT_PATH, CATEGORIES


def build_pipeline(algorithm="logistic"):
    if algorithm not in ("logistic", "linear_svm"):
        raise ValueError("Choose logistic or linear_svm.")
    classifier = LogisticRegression(max_iter=1000, random_state=42)
    if algorithm == "linear_svm":
        classifier = CalibratedClassifierCV(LinearSVC(random_state=42, max_iter=5000), cv=3)
    return Pipeline([
        ("tfidf", TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True)),
        ("classifier", classifier),
    ])


def train(data_path=DATA_PATH, model_path=MODEL_PATH, report_path=REPORT_PATH):
    from backend.data_health import dataset_quality
    quality = dataset_quality(data_path)
    if not quality["passed"]:
        raise ValueError("Training data failed the quality gate. Run python -m training.data_quality for details.")
    data = pd.read_csv(data_path)
    required = ["complaint_text", "issue_category"]
    if not set(required).issubset(data.columns):
        raise ValueError("Dataset needs complaint_text and issue_category columns.")
    if data[required].isna().any().any() or data.complaint_text.str.strip().eq("").any():
        raise ValueError("Training text and labels must not be missing or empty.")
    if set(data.issue_category) != set(CATEGORIES):
        raise ValueError("Dataset must contain the seven specified categories.")
    # Only text is an input. Routing/status/resolution columns cannot leak into features.
    train_indices, test_indices = train_test_split(
        data.index, test_size=0.2, random_state=42, stratify=data.issue_category)
    pipeline = build_pipeline()
    pipeline.fit(data.loc[train_indices, "complaint_text"], data.loc[train_indices, "issue_category"])
    expected = data.loc[test_indices, "issue_category"]
    predicted = pipeline.predict(data.loc[test_indices, "complaint_text"])
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    digest = hashlib.sha256(data_path.read_bytes()).hexdigest()
    version = f"tfidf-lr-{stamp}-{digest[:8]}"
    report = {
        "model_version": version, "dataset_sha256": digest,
        "rows": len(data), "columns": len(data.columns),
        "category_counts": data.issue_category.value_counts().to_dict(),
        "train_rows": len(train_indices), "test_rows": len(test_indices),
        "test_indices": [int(i) for i in test_indices], "random_state": 42,
        "accuracy": float(accuracy_score(expected, predicted)),
        "classification_report": classification_report(expected, predicted, output_dict=True, zero_division=0),
        "confusion_matrix": confusion_matrix(expected, predicted, labels=list(CATEGORIES)).tolist(),
        "confusion_matrix_labels": list(CATEGORIES), "sklearn_version": sklearn.__version__,
        "duplicate_texts": int(data.complaint_text.duplicated().sum()),
        "train_test_exact_text_overlap": len(set(data.loc[train_indices, "complaint_text"]) & set(data.loc[test_indices, "complaint_text"])),
        "limitation": "Synthetic templates may overlap between splits. These metrics do not establish real-world accuracy.",
    }
    model_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump({"pipeline": pipeline, "model_version": version, "dataset_sha256": digest}, model_path)
    report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


if __name__ == "__main__":
    if MODEL_PATH.exists():
        raise SystemExit("An active model already exists. Use training.evaluate to check it or training.retrain to create a candidate; baseline training will not overwrite a live model.")
    result = train()
    print(f"Trained {result['train_rows']} rows; tested {result['test_rows']} rows.")
    print(f"Accuracy: {result['accuracy']:.3f}; macro F1: {result['classification_report']['macro avg']['f1-score']:.3f}")
    print(f"Saved model: {MODEL_PATH}\nSaved report: {REPORT_PATH}")
