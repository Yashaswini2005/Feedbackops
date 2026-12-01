"""Live local inference check. Model output is saved separately from customer data."""
import json
from datetime import datetime, timezone
from backend.config import ROOT
from backend.genai import analyse_complaint
from backend.ollama_client import model_status
from backend.rag import retrieve


def run():
    status = model_status()
    if not status["ready"]:
        raise SystemExit(status["error"])
    cases = [
        "The payment page said failed, but my bank shows two charges of INR 1200 for the same order. Can you help with the duplicate debit?",
        "My headphones arrived with a cracked ear cup. I have my order reference but need to know the next step for a replacement.",
        "The parcel still has not arrived. I already told support that the delivery address is correct. What else do you need from me?",
    ]
    results = []
    for index, complaint in enumerate(cases, 1):
        context = {"order_reference": f"CHECK-CASE-{index}", "ticket_status": "Under Review", "policies": retrieve(complaint)}
        result = analyse_complaint(complaint, context=context)
        results.append({"complaint": complaint, "context": context, **result})
        print(result["extraction_status"], result["response_status"], round(result["generation_ms"] / 1000, 2), "seconds", flush=True)
    output = ROOT / "reports" / "qwen_live_check.json"
    output.write_text(json.dumps({"checked_at": datetime.now(timezone.utc).isoformat(),
        "model": status, "cases": results,
        "note": "Three synthetic smoke cases. Staff must assess factual accuracy and usefulness."}, indent=2), encoding="utf-8")
    if any(row["response_status"] != "success" or row["extraction_status"] != "success" for row in results):
        raise SystemExit("Some live checks failed validation. Inspect reports/qwen_live_check.json.")


if __name__ == "__main__":
    run()
