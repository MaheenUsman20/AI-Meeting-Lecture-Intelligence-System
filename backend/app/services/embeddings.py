from __future__ import annotations

import json
import pickle
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from app.core.config import get_settings
from app.ml.text_model import TfidfIndex

_encoder = None
SIMILARITY_CUTOFF = {"all-MiniLM-L6-v2": 0.35, "tfidf": 0.12}


@dataclass
class IndexedText:
    segment_id: str
    recording_id: str
    text: str
    start_seconds: float
    vector: list[float]
    model_name: str
    title: str
    recording_type: str


def release_encoder() -> None:
    global _encoder
    _encoder = None


def _minilm_vectors(texts: list[str]) -> list[list[float]]:
    global _encoder
    from sentence_transformers import SentenceTransformer

    if _encoder is None:
        _encoder = SentenceTransformer("all-MiniLM-L6-v2", device="cpu")
    vectors = _encoder.encode(texts, normalize_embeddings=True)
    return [vector.tolist() for vector in vectors]


def embed_corpus(texts: list[str], vectorizer_path: Path) -> tuple[str, list[list[float]], Path | None]:
    backend = get_settings().embedding_backend
    if backend != "tfidf":
        try:
            vectors = _minilm_vectors(texts)
            release_encoder()
            return "all-MiniLM-L6-v2", vectors, None
        except Exception:
            if backend == "minilm":
                raise
            release_encoder()
    index = TfidfIndex()
    vectors = index.fit_transform(texts)
    vectorizer_path.parent.mkdir(parents=True, exist_ok=True)
    with vectorizer_path.open("wb") as handle:
        pickle.dump(index, handle)
    return "tfidf", vectors, vectorizer_path


def embed_query(text: str, model_name: str, vectorizer_path: Path | None) -> list[float]:
    if model_name == "all-MiniLM-L6-v2":
        return _minilm_vectors([text])[0]
    if vectorizer_path is None or not vectorizer_path.exists():
        raise RuntimeError("The search index for this recording is missing.")
    with vectorizer_path.open("rb") as handle:
        index = pickle.load(handle)
    return index.transform([text])[0]


def cosine(left: list[float], right: list[float]) -> float:
    a = np.asarray(left, dtype=np.float32)
    b = np.asarray(right, dtype=np.float32)
    denom = float(np.linalg.norm(a) * np.linalg.norm(b))
    if denom == 0:
        return 0.0
    return float(np.dot(a, b) / denom)


def vector_to_json(vector: list[float]) -> str:
    return json.dumps(vector)


def vector_from_json(payload: str) -> list[float]:
    return json.loads(payload)


def cutoff_for(model_name: str) -> float:
    return SIMILARITY_CUTOFF.get(model_name, 0.35)
