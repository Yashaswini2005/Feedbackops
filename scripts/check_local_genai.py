"""Explicit genuine-model smoke check; never part of lightweight unit tests/CI."""
import json
from backend.config import ROOT
from backend.genai import analyse_complaint


def check():
    examples = [
        "My payment of INR 3500 was deducted, but my order failed.",
        "The parcel arrived today but the phone screen is cracked. I need help with the damaged product.",
        "My payment was deducted twice, but I still have not received an order confirmation.",
    ]
    results = []
    for index, text in enumerate(examples, 1):
        print(f"Running genuine local-model example {index}/{len(examples)}...", flush=True)
        result = analyse_complaint(text)
        results.append({"complaint": text, **result})
        print(f"Extraction={result['extraction_status']}; response={result['response_status']}; time={result['generation_ms']/1000:.2f}s", flush=True)
    target = ROOT / "reports" / "genai_live_checks.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Saved actual model outputs to {target}", flush=True)
    if not any(row["extraction_status"] == row["response_status"] == "success" for row in results):
        raise SystemExit("No example completed both tasks. Review actual outputs before demonstrating GenAI.")


if __name__ == "__main__":
    check()
