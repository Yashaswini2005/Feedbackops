"""Run both prompt versions on the same 30 labeled examples using the real model."""
import argparse
import hashlib
import json
from datetime import datetime, timezone
from pydantic import ValidationError
from backend import genai
from backend.config import ROOT, GENAI_MODEL_ID

CASES_PATH = ROOT / "data" / "prompt_regression_cases.json"
RESULTS_PATH = ROOT / "reports" / "prompt_regression.json"


def score_case(case, result):
    details = None
    raw = (result.get("raw_extraction") or "").strip()
    if raw.startswith("```json") and raw.endswith("```"):
        raw = raw[7:-3].strip()
    try:
        details = genai.ExtractedDetails.model_validate_json(raw)
    except ValidationError:
        pass
    issue_ok = amount_ok = status_ok = False
    if details:
        issue = details.issue.lower()
        issue_ok = all(any(term in issue for term in alternatives) for alternatives in case["issue_terms"])
        amount_ok = details.amount == case["amount"]
        status_ok = (details.order_status is None if case["order_status"] is None
                     else case["order_status"] in (details.order_status or "").lower())
    response = result.get("raw_response") or ""
    unsupported = False
    try:
        genai.validate_response(response)
    except genai.UnsafeDraft:
        unsupported = True
    except ValidationError:
        pass
    complete = (result["response_status"] == "success" and
                any(word in response.lower() for word in ("review", "investigat")) and
                any(word in response.lower() for word in ("support", "team")))
    return {"schema_valid": details is not None, "issue_match": bool(issue_ok),
            "amount_match": bool(amount_ok), "order_status_match": bool(status_ok),
            "field_accuracy": (int(issue_ok)+int(amount_ok)+int(status_ok))/3,
            "response_complete": bool(complete), "unsupported_claim": unsupported}


def summarise(rows):
    summary = {}
    for version in ("v1", "v2"):
        items = [row["scores"] for row in rows if row["prompt_version"] == version]
        summary[version] = {key: sum(item[key] for item in items)/len(items) if items else None
            for key in ("schema_valid", "field_accuracy", "response_complete", "unsupported_claim")}
        summary[version]["examples"] = len(items)
        summary[version]["available_examples"] = sum(bool(row.get("raw_extraction") or row.get("raw_response")) for row in rows if row["prompt_version"] == version)
    return summary


def recommendation(summary):
    first, second = summary["v1"], summary["v2"]
    if not first["examples"] or first["examples"] != second["examples"]:
        return "Not enough data"
    if any(item.get("available_examples",item["examples"]) < item["examples"] for item in (first,second)):
        return "Review required — model output was unavailable for some examples"
    worse = any(second[key] < first[key] for key in ("schema_valid", "field_accuracy", "response_complete"))
    worse = worse or second["unsupported_claim"] > first["unsupported_claim"]
    if worse:
        return "Review required — candidate regressed on at least one measure"
    if second["schema_valid"] < .8 or second["field_accuracy"] < .6 or second["response_complete"] < .7 or second["unsupported_claim"] > .05:
        return "Review required — minimum quality checks were not met"
    return "Eligible for human review — no measured regression"


def run(cases_path=CASES_PATH, output_path=RESULTS_PATH, analyser=None):
    generator = None
    if analyser is None:
        # Stop before writing comparison scores if the runtime cannot load.
        generator = genai.get_generator()
    analyser = analyser or genai.analyse_complaint
    cases = json.loads(cases_path.read_text(encoding="utf-8"))
    checksums = {version: genai.read_prompts(version)[2] for version in ("v1", "v2")}
    model_revision = getattr(generator, "revision", "injected-analyser")
    identity = {"dataset_sha256": hashlib.sha256(cases_path.read_bytes()).hexdigest(),
                "prompt_checksums": checksums, "model_revision": model_revision,
                "model_id": GENAI_MODEL_ID, "runtime_precision": "Ollama model quantization"}
    report = {**identity, "started_at": datetime.now(timezone.utc).isoformat(),
              "complete": False, "expected_calls": len(cases)*2, "rows": []}
    # Resume only exactly the same labeled cases, prompts and model revision.
    if output_path.exists():
        previous = json.loads(output_path.read_text(encoding="utf-8"))
        if all(previous.get(key) == value for key, value in identity.items()):
            report = previous
            interrupted = [row for row in report["rows"] if row.get("generation_ms",0) > 300000]
            if interrupted:
                # A sleeping/suspended machine can interrupt the soft generation
                # deadline. Preserve the original evidence and repeat those calls.
                archive = output_path.with_name(output_path.stem + "_interrupted.json")
                archive.write_text(json.dumps(previous, indent=2), encoding="utf-8")
                report["rows"] = [row for row in report["rows"] if row not in interrupted]
                report["complete"] = False
    completed = {(row["case_id"], row["prompt_version"]) for row in report["rows"]}
    output_path.parent.mkdir(parents=True, exist_ok=True)
    for case in cases:
        for version in ("v1", "v2"):
            if (case["id"], version) in completed:
                continue
            result = analyser(case["complaint"], version)
            report["rows"].append({"case_id": case["id"], "complaint": case["complaint"],
                **result, "scores": score_case(case, result)})
            report["summary"] = summarise(report["rows"])
            # Atomic replacement lets the dashboard read progress safely.
            temporary = output_path.with_suffix(".tmp")
            temporary.write_text(json.dumps(report, indent=2), encoding="utf-8")
            temporary.replace(output_path)
            print(f"Prompt regression: {len(report['rows'])}/{report['expected_calls']} completed", flush=True)
    report["complete"] = True
    report["summary"] = summarise(report["rows"])
    report["recommendation"] = recommendation(report["summary"])
    report["completed_at"] = datetime.now(timezone.utc).isoformat()
    output_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(report["recommendation"], flush=True)
    return report


if __name__ == "__main__":
    run()
