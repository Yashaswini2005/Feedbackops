"""Run the training-data gate without changing data or model artifacts."""
import argparse
import json
from pathlib import Path
from backend.config import DATA_PATH
from backend.data_health import dataset_quality

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=DATA_PATH)
    parser.add_argument("--output", type=Path, default=Path("reports/data_quality.json"))
    args = parser.parse_args()
    result = dataset_quality(args.data)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(f"Data quality: {'PASSED' if result['passed'] else 'BLOCKED'}; rows={result['rows']}; report={args.output}")
    raise SystemExit(0 if result["passed"] else 1)
