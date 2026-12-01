"""Read-only local setup checks for the FeedbackOps application."""
import importlib.util
import json
import sqlite3
import sys

from backend.config import DATA_PATH, DB_PATH, MODEL_PATH, REPORT_PATH, POLICY_PATH
from backend.ollama_client import model_status
from backend.classifier import load_model


def check():
    model = load_model()
    report = json.loads(REPORT_PATH.read_text(encoding="utf-8"))
    checks = {"python": sys.version.split()[0], "dataset_present": DATA_PATH.exists(),
        "classifier_present": MODEL_PATH.exists(),
        "classifier_report_matches": model["model_version"] == report["model_version"],
        "plotly_available": importlib.util.find_spec("plotly") is not None,
        "approved_policy_files": sum(p.read_text(encoding="utf-8").startswith("<!-- feedbackops:approved -->")
                                     for p in POLICY_PATH.glob("*.md")),
        "local_ai": model_status()}
    if DB_PATH.exists():
        with sqlite3.connect(DB_PATH.as_uri() + "?mode=ro", uri=True) as db:
            checks["database_integrity"] = db.execute("PRAGMA quick_check").fetchone()[0]
    else:
        checks["database_integrity"] = "Created on first app launch"
    print(json.dumps(checks, indent=2))
    return checks


if __name__ == "__main__":
    result = check()
    if not result["local_ai"]["ready"]:
        raise SystemExit(1)
