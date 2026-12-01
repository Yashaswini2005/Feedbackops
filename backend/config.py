from pathlib import Path
import os

ROOT = Path(__file__).resolve().parents[1]
DATA_PATH = ROOT / "data" / "feedbackops_750_synthetic.csv"
MODEL_PATH = ROOT / "models" / "classifier.joblib"
REPORT_PATH = ROOT / "reports" / "evaluation.json"
DB_PATH = Path(os.environ.get("FEEDBACKOPS_DB", str(ROOT / "data" / "feedbackops.db")))
CATEGORIES = ("Payment", "Delivery", "Refund", "Account", "Product", "Return", "General")
CONFIDENCE_THRESHOLD = 0.60
GENAI_MODEL_ID = os.environ.get("FEEDBACKOPS_OLLAMA_MODEL", "qwen3:1.7b")
LEGACY_MODEL_ID = "HuggingFaceTB/SmolLM2-360M-Instruct"
POLICY_PATH = ROOT / "data" / "policies"
GENAI_PATH = ROOT / "models" / "genai"
PROMPT_VERSION = "v3"
