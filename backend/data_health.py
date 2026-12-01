"""Transparent data checks and descriptive drift signals; no automatic retraining."""
import hashlib
import math
from collections import Counter
import pandas as pd
from backend.config import CATEGORIES, DATA_PATH, DB_PATH
from backend.database import connect
from backend.support import require_support

MIN_DRIFT_ROWS = 30


def quality_report(frame, require_labels=True):
    required = ["complaint_text"] + (["issue_category"] if require_labels else [])
    missing = sorted(set(required) - set(frame.columns))
    result = {"rows": len(frame), "missing_columns": missing, "issues": [],
              "invalid_text": 0, "invalid_labels": 0, "duplicate_text": 0,
              "category_counts": {}, "missing_categories": [], "passed": False}
    if missing or frame.empty:
        return result
    texts = frame.complaint_text.fillna("").astype(str).str.strip()
    invalid = frame.complaint_text.isna() | ~frame.complaint_text.map(lambda v: isinstance(v, str)) | ~texts.str.len().between(10, 4000)
    normalised = texts.str.lower().str.split().str.join(" ")
    duplicates = normalised.duplicated() & ~invalid
    checks = [(invalid, "Complaint must be text with 10 to 4000 characters"),
              (duplicates, "Repeated complaint after normalising case and spaces")]
    result.update(invalid_text=int(invalid.sum()), duplicate_text=int(duplicates.sum()))
    if require_labels:
        bad_labels = ~frame.issue_category.isin(CATEGORIES)
        result["invalid_labels"] = int(bad_labels.sum())
        result["category_counts"] = {c: int((frame.issue_category == c).sum()) for c in CATEGORIES}
        result["missing_categories"] = [c for c, n in result["category_counts"].items() if n == 0]
        checks.append((bad_labels, "Category must exactly match one of the seven supported categories"))
    for mask, message in checks:
        for index in range(len(frame)):
            if bool(mask.iloc[index]):
                result["issues"].append({"csv_row": index + 2, "problem": message})
    result["passed"] = not result["issues"] and not result["missing_categories"]
    return result


def dataset_quality(path=DATA_PATH):
    result = quality_report(pd.read_csv(path))
    result["dataset_sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
    return result


def js_divergence(left, right):
    """Jensen-Shannon divergence in bits, bounded between zero and one."""
    keys = set(left) | set(right)
    ltotal, rtotal = sum(left.values()), sum(right.values())
    if not ltotal or not rtotal:
        return None
    score = 0.0
    for key in keys:
        p, q = left.get(key, 0)/ltotal, right.get(key, 0)/rtotal
        middle = (p+q)/2
        if p: score += .5*p*math.log2(p/middle)
        if q: score += .5*q*math.log2(q/middle)
    return max(0.0, min(1.0, score))


def recent_complaints(account_id, limit=100, path=DB_PATH):
    if limit not in (30, 50, 100, 200):
        raise ValueError("Choose a supported recent-ticket window.")
    with connect(path) as db:
        require_support(db, account_id)
        return pd.read_sql_query("SELECT complaint_text FROM tickets ORDER BY created_at DESC, ticket_id DESC LIMIT ?", db, params=(limit,))


def drift_report(reference_texts, current_texts, artifact):
    """Compare both batches with the same active classifier; labels are predictions."""
    def clean(values):
        return [v.strip() for v in values if isinstance(v, str) and 10 <= len(v.strip()) <= 4000]
    reference, current = clean(reference_texts), clean(current_texts)
    result = {"reference_rows": len(reference), "current_rows": len(current),
              "excluded_current_rows": len(current_texts)-len(current),
              "minimum_rows": MIN_DRIFT_ROWS, "model_version": artifact["model_version"],
              "status": "Not enough data", "signals": [], "category_mix": [],
              "js_divergence": None, "mean_length_change_pct": None, "unknown_word_increase_pp": None}
    if not reference or not current:
        return result
    pipeline = artifact["pipeline"]
    vectorizer = pipeline.named_steps["tfidf"]
    vocabulary = vectorizer.vocabulary_
    analyse = vectorizer.build_analyzer()
    def unknown_share(texts):
        tokens = [token for text in texts for token in analyse(text) if " " not in token]
        return sum(token not in vocabulary for token in tokens)/len(tokens) if tokens else 0.0
    base_mix = Counter(pipeline.predict(reference))
    new_mix = Counter(pipeline.predict(current))
    length_change = 100*(sum(map(len, current))/len(current)/(sum(map(len, reference))/len(reference))-1)
    unknown_increase = 100*(unknown_share(current)-unknown_share(reference))
    score = js_divergence(base_mix, new_mix)
    result.update(js_divergence=score, mean_length_change_pct=length_change,
                  unknown_word_increase_pp=unknown_increase,
                  reference_unknown_pct=100*unknown_share(reference), current_unknown_pct=100*unknown_share(current),
                  category_mix=[{"Category": c, "Reference %": 100*base_mix[c]/len(reference), "Recent %": 100*new_mix[c]/len(current)} for c in CATEGORIES])
    if min(len(reference), len(current)) < MIN_DRIFT_ROWS:
        return result
    if score >= .10: result["signals"].append("Predicted category mix changed (JSD at least 0.10)")
    if abs(length_change) >= 40: result["signals"].append("Average complaint length changed by at least 40%")
    if unknown_increase >= 15: result["signals"].append("Unfamiliar word share increased by at least 15 percentage points")
    result["status"] = "Review suggested" if result["signals"] else "No threshold crossed"
    return result
