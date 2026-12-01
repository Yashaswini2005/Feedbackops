"""Recompute held-out accuracy without fitting on evaluation examples."""
import json
import hashlib
import pandas as pd
from sklearn.metrics import accuracy_score
from backend.config import DATA_PATH, REPORT_PATH
from backend.classifier import load_model


if __name__ == "__main__":
    report = json.loads(REPORT_PATH.read_text(encoding="utf-8"))
    artifact = load_model()
    digest = hashlib.sha256(DATA_PATH.read_bytes()).hexdigest()
    if digest != report["dataset_sha256"] or artifact["model_version"] != report["model_version"]:
        raise ValueError("Dataset/model changed. Train again before evaluating.")
    held_out = pd.read_csv(DATA_PATH).iloc[report["test_indices"]]
    score = accuracy_score(held_out.issue_category, artifact["pipeline"].predict(held_out.complaint_text))
    print(f"Held-out synthetic accuracy: {score:.3f}")
    if score < 0.65:
        raise SystemExit("Evaluation below the academic baseline (0.65); review the model.")
