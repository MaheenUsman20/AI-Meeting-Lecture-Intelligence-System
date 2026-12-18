from __future__ import annotations

import json
import pickle
from functools import lru_cache

from app.core.config import get_settings
from app.core.exceptions import AppError
from app.ml.text_model import TextClassifier

TOPIC_LABELS = [
    "introduction",
    "theory",
    "definition",
    "example",
    "discussion",
    "question_and_answer",
    "conclusion",
]
DISCOURSE_LABELS = ["informational", "question", "action_item", "decision", "definition"]


@lru_cache
def _load(name: str) -> TextClassifier:
    path = get_settings().artifact_path / f"{name}.pkl"
    if not path.exists():
        raise AppError(500, "The text classifiers are not trained yet.")
    with path.open("rb") as handle:
        model = pickle.load(handle)
    if not isinstance(model, TextClassifier):
        raise AppError(500, "The text classifiers are not trained yet.")
    return model


def _predict(name: str, text: str) -> tuple[str, float]:
    model = _load(name)
    probabilities = model.predict_proba([text])[0]
    index = int(probabilities.argmax())
    return model.classes[index], float(probabilities[index])


def classify_topic(text: str) -> tuple[str, float]:
    label, confidence = _predict("topic_classifier", text)
    if label not in TOPIC_LABELS:
        return "discussion", confidence
    return label, confidence


def classify_discourse(text: str) -> tuple[str, float]:
    label, confidence = _predict("discourse_classifier", text)
    if label not in DISCOURSE_LABELS:
        return "informational", confidence
    return label, confidence


def importance_score(text: str) -> float:
    label, confidence = _predict("importance_ranker", text)
    if label == "1":
        return confidence
    return 1.0 - confidence


def metrics_document() -> dict:
    path = get_settings().artifact_path / "metrics.json"
    if not path.exists():
        raise AppError(500, "The text classifiers are not trained yet.")
    return json.loads(path.read_text(encoding="utf-8"))
