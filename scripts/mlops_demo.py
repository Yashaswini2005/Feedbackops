"""Reproducible isolated demonstration; no live model or tickets are changed."""
import json
from pathlib import Path
from uuid import uuid4
from backend.config import ROOT
from backend.database import init_database, connect, now
from backend.auth import create_account
from backend.classifier import load_model, predict_complaint
from training.train import train
from training.retrain import train_candidate, promote
from training.registry import rollback, history

DEMO = ROOT/"reports"/"mlops_demo"


def run(folder=DEMO):
    folder = Path(folder)
    if (folder/"summary.json").exists():
        return json.loads((folder/"summary.json").read_text(encoding="utf-8"))
    model, report = folder/"models"/"classifier.joblib", folder/"reports"/"evaluation.json"
    database = folder/"demo.db"
    baseline = train(model_path=model, report_path=report)
    init_database(database)
    with connect(database) as db:
        seeded = db.execute("SELECT 1 FROM customers WHERE customer_id='DEMO-STAFF'").fetchone()
    if not seeded:
        create_account("DEMO-STAFF", "Isolated demo reviewer", "demo-reviewer@example.invalid", uuid4().hex, "support", database)
        create_account("DEMO-CUSTOMER", "Isolated demo customer", "demo-customer@example.invalid", uuid4().hex, "customer", database)
        text = "My payment was deducted twice for my online order and the confirmation email never arrived."
        prediction = predict_complaint(text, load_model(model))
        with connect(database) as db:
            db.execute("""INSERT INTO tickets (ticket_id,customer_id,customer_name,customer_email,order_id,complaint_text,category,priority,assigned_team,status,created_at)
                VALUES ('DEMO-TICKET','DEMO-CUSTOMER','Isolated demo customer','demo-customer@example.invalid','DEMO-ORDER',?,'Payment','High','Payment Support','Open',?)""", (text, now()))
            db.execute("INSERT INTO predictions(ticket_id,category,confidence,human_review,model_version,processing_ms,created_at) VALUES ('DEMO-TICKET',?,?,0,?,0,?)", (prediction["category"], prediction["confidence"], baseline["model_version"], now()))
            db.execute("INSERT INTO verified_labels VALUES ('DEMO-TICKET','Payment',?,'DEMO-STAFF',?,1)", (baseline["model_version"], now()))
    candidate = train_candidate(database, model, report, model.parent/"candidates")
    promote(candidate["model_version"], model, report, model.parent/"candidates", model.parent/"archive")
    rollback(baseline["model_version"], "Professor demonstration of restoring the baseline", model, report)
    summary = {"workspace": "Isolated demonstration only", "baseline": baseline["model_version"],
               "candidate": candidate["model_version"], "candidate_accuracy": candidate["accuracy"],
               "active_after_rollback": load_model(model)["model_version"], "history": history(model, report)}
    (folder/"summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
