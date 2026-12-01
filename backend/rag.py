"""Small local policy retriever. Rebuild only when policy contents change."""
from functools import lru_cache
import hashlib
import re

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from backend.config import POLICY_PATH


def redact(text):
    text = re.sub(r"[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}", "[email removed]", str(text))
    text = re.sub(r"\b(?:\d[ -]?){13,19}\b", "[payment number removed]", text)
    text = re.sub(r"(?i)\b(password|otp|verification code)\s*(?:is|:|=)?\s*\S+", r"\1 [removed]", text)
    return text


@lru_cache(maxsize=4)
def _index(documents):
    chunks = []
    for filename, content in documents:
        # Files need explicit opt-in. Draft company policies never enter retrieval.
        if not content.startswith("<!-- feedbackops:approved -->"):
            continue
        for number, paragraph in enumerate(content.split("\n\n")):
            clean = paragraph.replace("<!-- feedbackops:approved -->", "").strip()
            if len(clean) > 50:
                chunks.append({"source": f"{filename}#{number}", "text": clean[:1600],
                               "sha256": hashlib.sha256(content.encode()).hexdigest()})
    if not chunks:
        return [], None, None
    vectorizer = TfidfVectorizer(ngram_range=(1, 2), stop_words="english", sublinear_tf=True)
    matrix = vectorizer.fit_transform([chunk["text"] for chunk in chunks])
    return chunks, vectorizer, matrix


def retrieve(query, policy_path=POLICY_PATH, limit=3):
    documents = tuple((p.name, p.read_text(encoding="utf-8"))
                      for p in sorted(policy_path.glob("*.md")) if p.stat().st_size <= 100_000)
    chunks, vectorizer, matrix = _index(documents)
    if vectorizer is None:
        return []
    scores = cosine_similarity(vectorizer.transform([query[:6000]]), matrix)[0]
    return [{**chunks[i], "score": float(scores[i])}
            for i in scores.argsort()[::-1][:limit] if scores[i] >= 0.05]
