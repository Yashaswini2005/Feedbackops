import joblib
from backend.config import MODEL_PATH, CONFIDENCE_THRESHOLD


def load_model(path=MODEL_PATH):
    """Load only the trusted locally trained artifact, never customer uploads."""
    if not path.exists():
        raise FileNotFoundError("Train the classifier with python -m training.train first.")
    return joblib.load(path)


def predict_complaint(text, artifact):
    pipeline = artifact["pipeline"]
    probabilities = pipeline.predict_proba([text])[0]
    index = probabilities.argmax()
    confidence = float(probabilities[index])
    return {
        "category": str(pipeline.classes_[index]),
        "confidence": confidence,
        "human_review": confidence < CONFIDENCE_THRESHOLD,
        "model_version": artifact["model_version"],
    }
