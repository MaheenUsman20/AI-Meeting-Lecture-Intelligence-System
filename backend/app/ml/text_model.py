"""TF-IDF logistic regression implemented with NumPy.

scikit-learn's compiled extensions are blocked by Windows application control
on this machine, so training and inference use this model instead.
"""

from __future__ import annotations

import re
from collections import Counter

import numpy as np

_TOKEN = re.compile(r"[a-z0-9']+")


def tokenize(text: str) -> list[str]:
    words = _TOKEN.findall(text.lower())
    tokens = list(words)
    tokens.extend(f"{left} {right}" for left, right in zip(words, words[1:], strict=False))
    return tokens


class TextClassifier:
    def __init__(self) -> None:
        self.vocabulary: dict[str, int] = {}
        self.idf = np.zeros(0, dtype=np.float32)
        self.weights = np.zeros((0, 0), dtype=np.float32)
        self.bias = np.zeros(0, dtype=np.float32)
        self.classes: list[str] = []

    def fit(self, texts: list[str], labels: list[str], epochs: int = 80, learning_rate: float = 0.8) -> TextClassifier:
        self.classes = sorted(set(labels))
        documents = [tokenize(text) for text in texts]
        document_frequency: Counter[str] = Counter()
        for tokens in documents:
            document_frequency.update(set(tokens))
        kept = [token for token, _count in document_frequency.most_common(5000)]
        self.vocabulary = {token: index for index, token in enumerate(kept)}
        count = max(1, len(documents))
        self.idf = np.array(
            [np.log((1 + count) / (1 + document_frequency[token])) + 1 for token in kept],
            dtype=np.float32,
        )
        features = self._matrix(documents)
        targets = np.array([self.classes.index(label) for label in labels], dtype=np.int64)
        class_count = len(self.classes)
        self.weights = np.zeros((class_count, features.shape[1]), dtype=np.float32)
        self.bias = np.zeros(class_count, dtype=np.float32)
        present = np.bincount(targets, minlength=class_count).astype(np.float32)
        class_weight = np.where(present > 0, len(targets) / (class_count * present), 1.0).astype(np.float32)
        sample_weight = class_weight[targets]
        for _epoch in range(epochs):
            scores = features @ self.weights.T + self.bias
            scores -= scores.max(axis=1, keepdims=True)
            probabilities = np.exp(scores)
            probabilities /= probabilities.sum(axis=1, keepdims=True)
            observed = np.zeros_like(probabilities)
            observed[np.arange(len(targets)), targets] = 1.0
            gradient = (probabilities - observed) * sample_weight[:, None] / len(targets)
            self.weights -= learning_rate * (gradient.T @ features + 0.001 * self.weights)
            self.bias -= learning_rate * gradient.sum(axis=0)
        return self

    def predict_proba(self, texts: list[str]) -> np.ndarray:
        features = self._matrix([tokenize(text) for text in texts])
        scores = features @ self.weights.T + self.bias
        scores -= scores.max(axis=1, keepdims=True)
        probabilities = np.exp(scores)
        probabilities /= np.maximum(probabilities.sum(axis=1, keepdims=True), 1e-8)
        return probabilities

    def predict(self, texts: list[str]) -> list[str]:
        if not texts:
            return []
        indexes = self.predict_proba(texts).argmax(axis=1)
        return [self.classes[int(index)] for index in indexes]

    def _matrix(self, documents: list[list[str]]) -> np.ndarray:
        width = max(1, len(self.vocabulary))
        rows = np.zeros((len(documents), width), dtype=np.float32)
        for row_index, tokens in enumerate(documents):
            counts = Counter(token for token in tokens if token in self.vocabulary)
            total = sum(counts.values()) or 1
            for token, count in counts.items():
                column = self.vocabulary[token]
                rows[row_index, column] = (count / total) * self.idf[column]
            norm = float(np.linalg.norm(rows[row_index]))
            if norm:
                rows[row_index] /= norm
        return rows


class TfidfIndex:
    def __init__(self) -> None:
        self.vocabulary: dict[str, int] = {}
        self.idf = np.zeros(0, dtype=np.float32)

    def fit_transform(self, texts: list[str]) -> list[list[float]]:
        documents = [tokenize(text) for text in texts]
        document_frequency: Counter[str] = Counter()
        for tokens in documents:
            document_frequency.update(set(tokens))
        kept = [token for token, _count in document_frequency.most_common(256)]
        self.vocabulary = {token: index for index, token in enumerate(kept)}
        count = max(1, len(documents))
        self.idf = np.array(
            [np.log((1 + count) / (1 + document_frequency[token])) + 1 for token in kept],
            dtype=np.float32,
        )
        return self._vectors(documents)

    def transform(self, texts: list[str]) -> list[list[float]]:
        return self._vectors([tokenize(text) for text in texts])

    def _vectors(self, documents: list[list[str]]) -> list[list[float]]:
        rows: list[list[float]] = []
        width = max(1, len(self.vocabulary))
        for tokens in documents:
            vector = np.zeros(width, dtype=np.float32)
            counts = Counter(token for token in tokens if token in self.vocabulary)
            total = sum(counts.values()) or 1
            for token, count in counts.items():
                column = self.vocabulary[token]
                vector[column] = (count / total) * float(self.idf[column])
            norm = float(np.linalg.norm(vector))
            if norm:
                vector /= norm
            rows.append(vector.tolist())
        return rows
