"""Read real records; missing measurements remain None, never invented scores."""
import json
from datetime import datetime, timezone
import pandas as pd
from backend.config import DB_PATH, REPORT_PATH, MODEL_PATH
from backend.database import connect
from backend.classifier import load_model
from backend.support import require_support


def percent(numerator, denominator):
    return 100 * numerator / denominator if denominator else None


def read_evaluation(report_path=REPORT_PATH, model_path=MODEL_PATH):
    try:
        report = json.loads(report_path.read_text(encoding="utf-8"))
        if report["model_version"] != load_model(model_path)["model_version"]:
            return None
        return report
    except (OSError, ValueError, KeyError):
        return None


def monitoring_snapshot(account_id, path=DB_PATH):
    with connect(path) as db:
        require_support(db, account_id)
        tickets = pd.read_sql_query("SELECT * FROM tickets", db)
        predictions = pd.read_sql_query("SELECT * FROM predictions", db)
        corrections = pd.read_sql_query("SELECT * FROM corrections", db)
        labels = pd.read_sql_query("SELECT * FROM verified_labels", db)
        generations = pd.read_sql_query("SELECT * FROM generated_responses", db)
        feedback = pd.read_sql_query("SELECT * FROM feedback", db)
    total = len(predictions)
    verified = predictions.merge(labels, on="ticket_id", suffixes=("", "_verified"))
    # Labels are about the original stored prediction version, not a later model.
    verified = verified[verified.model_version == verified.model_version_verified]
    requests = generations[generations.model_id != "manual"].copy()
    completed = requests[(requests.extraction_status != "pending") & (requests.response_status != "pending")]
    success = (completed.extraction_status == "success") & (completed.response_status == "success")
    valid_json = completed.extraction_status.isin(["success", "ungrounded"])
    finished = tickets[tickets.resolved_at.notna()]
    resolution_minutes = None
    if len(finished):
        durations = pd.to_datetime(finished.resolved_at, utc=True) - pd.to_datetime(finished.created_at, utc=True)
        resolution_minutes = float(durations.dt.total_seconds().mean() / 60)
    edited = generations[generations.edited_draft.notna() & generations.generated_draft.notna()]
    edited_count = int((edited.edited_draft != edited.generated_draft).sum())
    return {
        "total_predictions": total,
        "correction_rate": percent(corrections.ticket_id.nunique(), total),
        "low_confidence_pct": percent(int(predictions.human_review.sum()), total),
        "average_processing_ms": float(predictions.processing_ms.mean()) if total else None,
        "verified_count": len(verified),
        "live_accuracy": percent(int((verified.category == verified.verified_category).sum()), len(verified)),
        "genai_requests": len(requests), "genai_completed": len(completed),
        "genai_successes": int(success.sum()), "genai_failures": int((~success).sum()),
        "genai_pending": len(requests)-len(completed),
        "invalid_json": int((completed.extraction_status == "invalid_json").sum()),
        "json_validity_pct": percent(int(valid_json.sum()), len(completed)),
        "genai_success_pct": percent(int(success.sum()), len(completed)),
        "average_generation_ms": float(completed.generation_ms.mean()) if len(completed) else None,
        "human_edited_responses": edited_count,
        "total_tickets": len(tickets),
        "unresolved_tickets": int((~tickets.status.isin(["Resolved", "Closed"])).sum()),
        "average_resolution_minutes": resolution_minutes,
        "customer_satisfaction": float(feedback.rating.mean()) if len(feedback) else None,
        "tickets": tickets, "predictions": predictions, "generations": generations,
        "labels": labels, "feedback": feedback,
    }


def sla_table(tickets):
    """A transparent academic resolution target, not a customer guarantee."""
    result = tickets.copy()
    if result.empty:
        return result
    targets = {"Critical": 60, "High": 240, "Medium": 480, "Low": 1440}
    now = datetime.now(timezone.utc)
    end = pd.to_datetime(result.resolved_at, utc=True).fillna(pd.Timestamp(now))
    elapsed = (end-pd.to_datetime(result.created_at, utc=True)).dt.total_seconds()/60
    result["target_minutes"] = result.priority.map(targets)
    result["sla_state"] = ["Over target" if age > target else "Within target"
        for age, target in zip(elapsed, result.target_minutes)]
    return result


def generation_cohorts(generations):
    """Separate historical and current AI measurements by model and prompt."""
    rows = []
    requests = generations[generations.model_id != "manual"]
    for (model, prompt), group in requests.groupby(["model_id", "prompt_version"]):
        completed = group[(group.extraction_status != "pending") & (group.response_status != "pending")]
        passed = (completed.extraction_status == "success") & (completed.response_status == "success")
        rows.append({"Model": model, "Prompt": prompt, "Attempts": len(group),
            "Completed": len(completed), "Validated": int(passed.sum()),
            "Average seconds": float(completed.generation_ms.mean() / 1000) if len(completed) else None})
    return pd.DataFrame(rows)
