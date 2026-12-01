"""Wraps the trained TF-IDF + LinearSVC model so the app can score stories."""
import re

import joblib
import numpy as np

from src.data.preprocess import clean_batch
from src.news.config import CALIBRATOR_PATH, MODEL_PATH, VECTORIZER_PATH


def _prep(text):
    # Same vectorized steps process_dataset() ran before spaCy at training time.
    text = str(text).lower()
    text = re.sub(r"http\S+", "", text)
    return re.sub(r"[^a-zA-Z ]", "", text)


class NewsClassifier:

    def __init__(self):
        self.model = joblib.load(MODEL_PATH)
        self.vectorizer = joblib.load(VECTORIZER_PATH)
        # Calibrated probabilities if `python -m src.models.calibrate` has been run.
        self.calibrator = joblib.load(CALIBRATOR_PATH) if CALIBRATOR_PATH.exists() else None
        self.categories = [str(c) for c in self.model.classes_]
        self.calibrated = self.calibrator is not None

    def _probabilities(self, X):
        if self.calibrator is not None:
            return self.calibrator.predict_proba(X)
        # Fallback: softmax over SVM margins (relative score, not a probability).
        margins = np.atleast_2d(self.model.decision_function(X))
        exp = np.exp(margins - margins.max(axis=1, keepdims=True))
        return exp / exp.sum(axis=1, keepdims=True)

    def classify(self, texts):
        """Return one {category, confidence, scores} dict per input text."""
        if not texts:
            return []

        cleaned = clean_batch([_prep(t) for t in texts])
        probs = self._probabilities(self.vectorizer.transform(cleaned))

        results = []
        for row in probs:
            best = int(row.argmax())
            results.append({
                "category": self.categories[best],
                "confidence": round(float(row[best]), 4),
                "scores": {c: round(float(p), 4) for c, p in zip(self.categories, row)},
            })
        return results
