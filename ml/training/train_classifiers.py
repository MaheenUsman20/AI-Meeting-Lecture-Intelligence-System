"""Train the topic, discourse, and importance classifiers.

Run from the repo with the backend virtualenv:

    backend\\.venv\\Scripts\\python.exe ml\\training\\train_classifiers.py

Whisper is not trained here. These three classifiers are fit on the sentences
below and scored on a separate hand-written set. The trainer uses NumPy
because scikit-learn's native module is blocked by Windows application control.
"""

from __future__ import annotations

import json
import pickle
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT.parent / "backend"))

from app.ml.text_model import TextClassifier  # noqa: E402

ARTIFACTS = ROOT / "artifacts"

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

SUBJECTS = [
    "gradient descent",
    "supply and demand",
    "photosynthesis",
    "database indexes",
    "the water cycle",
    "binary search",
    "compound interest",
    "osmosis",
    "a primary key",
    "recursion",
    "inflation",
    "the TCP handshake",
]


def _fill(templates: list[str], label: str) -> list[tuple[str, str]]:
    rows: list[tuple[str, str]] = []
    for subject in SUBJECTS:
        for template in templates:
            rows.append((template.format(s=subject, S=subject[:1].upper() + subject[1:]), label))
    return rows


def topic_training() -> list[tuple[str, str]]:
    groups = {
        "introduction": [
            "Today we will study {s}.",
            "This lecture begins with {s}.",
            "Welcome, our goal is to understand {s}.",
            "We start with an overview of {s}.",
            "The session opens by introducing {s}.",
        ],
        "theory": [
            "The theory of {s} explains the mechanism.",
            "The model of {s} works by applying a fixed rule.",
            "The principle behind {s} is what we derive next.",
            "{S} works by repeating the same underlying step.",
            "The mechanism of {s} follows from the earlier equation.",
        ],
        "definition": [
            "{S} is defined as a precise idea with a fixed meaning.",
            "We define {s} as the term used in this section.",
            "{S} refers to the concept named in the notes.",
            "{S} means the formal object introduced here.",
            "By definition, {s} has the meaning given in the slide.",
        ],
        "example": [
            "For example, {s} shows up in a concrete case.",
            "For instance, consider how {s} appears in practice.",
            "Suppose we apply {s} to a small worked case.",
            "Consider a situation where {s} is the main event.",
            "Imagine a classroom example built around {s}.",
        ],
        "discussion": [
            "Let's discuss how {s} changes the earlier point.",
            "On the other hand, {s} can be read differently.",
            "What do you think about the role of {s}?",
            "One view is that {s} matters more than the alternative.",
            "However, {s} is still open for debate.",
        ],
        "question_and_answer": [
            "Any questions about {s} before we move on?",
            "Who can explain {s} in one sentence?",
            "Why does {s} behave that way?",
            "How does {s} follow from the previous step?",
            "Could someone answer the question on {s}?",
        ],
        "conclusion": [
            "In summary, {s} is the point to remember.",
            "To conclude, {s} is what the session established.",
            "The takeaway is the role of {s}.",
            "Finally, we covered {s} and where it applies.",
            "We close by restating {s}.",
        ],
    }
    rows: list[tuple[str, str]] = []
    for label, templates in groups.items():
        rows.extend(_fill(templates, label))
    return rows


def topic_holdout() -> list[tuple[str, str]]:
    return [
        ("This morning's class starts with an overview of sorting.", "introduction"),
        ("Our goal today is to see why caches exist.", "introduction"),
        ("Welcome everyone, we open with the agenda for the lab.", "introduction"),
        ("The session begins by setting the question we will answer.", "introduction"),
        ("The mechanism works by repeatedly comparing neighbors.", "theory"),
        ("The principle says force equals mass times acceleration.", "theory"),
        ("This model works by updating a weight after each error.", "theory"),
        ("The underlying rule follows from conservation of energy.", "theory"),
        ("A stack means a last-in first-out collection.", "definition"),
        ("We define velocity as the rate of change of position.", "definition"),
        ("Normalization refers to removing repeated copies of a fact.", "definition"),
        ("By definition, a prime number has exactly two divisors.", "definition"),
        ("Consider a bakery that raises prices after a festival.", "example"),
        ("Suppose a student searches a sorted shelf of books.", "example"),
        ("For instance, a leaf stores sugar after a sunny hour.", "example"),
        ("Imagine a queue of people waiting at a ticket window.", "example"),
        ("What do you think about the assumption we just used?", "discussion"),
        ("On the other hand, the second method uses less memory.", "discussion"),
        ("Let's discuss whether the policy is fair.", "discussion"),
        ("However, the group has not agreed on the cause.", "discussion"),
        ("Could someone explain the second step?", "question_and_answer"),
        ("Any questions before the break?", "question_and_answer"),
        ("Why does the loop stop at that index?", "question_and_answer"),
        ("Who can tell me the name of the middle step?", "question_and_answer"),
        ("To conclude, the procedure finishes in linear time.", "conclusion"),
        ("The takeaway is to measure before you optimize.", "conclusion"),
        ("In summary, plants store captured light as sugar.", "conclusion"),
        ("Finally, the decision stands and the meeting is over.", "conclusion"),
    ]


def discourse_training() -> list[tuple[str, str]]:
    groups = {
        "informational": [
            "The lecture continues with the next section on {s}.",
            "Attendance was recorded at the start of class.",
            "The slide shows the schedule for {s}.",
            "We are still on the middle portion of {s}.",
            "The room will stay open after the session.",
        ],
        "question": [
            "What is the main idea of {s}?",
            "Why does {s} matter here?",
            "How should we read the result about {s}?",
            "Can you clarify the point about {s}?",
            "Which step of {s} comes first?",
        ],
        "action_item": [
            "Alex will send the notes on {s} by Friday.",
            "Sam needs to update the diagram of {s}.",
            "Please review the draft about {s} before Monday.",
            "Jordan should book the room for the {s} session.",
            "I will share the recording of {s} tomorrow.",
        ],
        "decision": [
            "We decided to adopt {s} for the project.",
            "The group agreed that {s} is the chosen approach.",
            "It was decided to postpone {s} until next month.",
            "The decision is to keep {s} in the final plan.",
            "We agreed to drop the alternative to {s}.",
        ],
        "definition": [
            "{S} is defined as the formal term in this unit.",
            "{S} means the object named on the board.",
            "{S} refers to the standard definition in the text.",
            "We define {s} with the wording from the textbook.",
            "By definition, {s} has one agreed meaning.",
        ],
    }
    rows: list[tuple[str, str]] = []
    for label, templates in groups.items():
        rows.extend(_fill(templates, label))
    return rows


def discourse_holdout() -> list[tuple[str, str]]:
    return [
        ("The next slide lists the reading for Thursday.", "informational"),
        ("Class meets again in the same room.", "informational"),
        ("The chart on the wall shows last year's numbers.", "informational"),
        ("We are halfway through the scheduled hour.", "informational"),
        ("Where does the second formula come from?", "question"),
        ("Can you repeat the name of that dataset?", "question"),
        ("Which option did the author reject?", "question"),
        ("Why is the sample limited to one city?", "question"),
        ("Priya will email the summary by Thursday.", "action_item"),
        ("Chris needs to upload the spreadsheet before Friday.", "action_item"),
        ("Please send the revised figure by Monday.", "action_item"),
        ("I will call the vendor tomorrow.", "action_item"),
        ("The committee agreed to fund the pilot.", "decision"),
        ("We decided to use the shorter outline.", "decision"),
        ("It was decided that the lab stays on Wednesday.", "decision"),
        ("The decision is to archive the old dataset.", "decision"),
        ("A vertex means a point where edges meet.", "definition"),
        ("We define momentum as mass times velocity.", "definition"),
        ("Latency refers to the wait before the first byte.", "definition"),
        ("By definition, an integer has no fractional part.", "definition"),
    ]


def importance_rows() -> list[tuple[str, int]]:
    rows: list[tuple[str, int]] = []
    for text, label in discourse_training():
        rows.append((text, 0 if label == "informational" else 1))
    return rows


def importance_holdout() -> list[tuple[str, int]]:
    rows: list[tuple[str, int]] = []
    for text, label in discourse_holdout():
        rows.append((text, 0 if label == "informational" else 1))
    return rows


def _scores(expected: list[str], predicted: list[str], labels: list[str]) -> dict:
    matrix = [[0 for _label in labels] for _label in labels]
    index = {label: position for position, label in enumerate(labels)}
    for truth, guess in zip(expected, predicted, strict=True):
        if truth in index and guess in index:
            matrix[index[truth]][index[guess]] += 1
    per_class = {}
    precisions = []
    recalls = []
    f1s = []
    supports = []
    for label in labels:
        row = index[label]
        support = sum(matrix[row])
        predicted_count = sum(matrix[other][row] for other in range(len(labels)))
        correct = matrix[row][row]
        precision = correct / predicted_count if predicted_count else 0.0
        recall = correct / support if support else 0.0
        f1 = (2 * precision * recall / (precision + recall)) if precision + recall else 0.0
        per_class[label] = {"precision": precision, "recall": recall, "f1-score": f1, "support": support}
        precisions.append(precision)
        recalls.append(recall)
        f1s.append(f1)
        supports.append(support)
    total = sum(supports) or 1
    return {
        "accuracy": sum(matrix[i][i] for i in range(len(labels))) / total,
        "precision": sum(value * support for value, support in zip(precisions, supports, strict=True)) / total,
        "recall": sum(value * support for value, support in zip(recalls, supports, strict=True)) / total,
        "f1": sum(value * support for value, support in zip(f1s, supports, strict=True)) / total,
        "per_class": per_class,
        "confusion_matrix": matrix,
    }


def fit_and_score(name: str, train_rows: list[tuple[str, str]], test_rows: list[tuple[str, str]], labels: list[str]):
    train_x, train_y = zip(*train_rows, strict=True)
    test_x, test_y = zip(*test_rows, strict=True)
    model = TextClassifier().fit(list(train_x), list(train_y))
    predicted = model.predict(list(test_x))
    report = _scores(list(test_y), predicted, labels)
    with (ARTIFACTS / f"{name}.pkl").open("wb") as handle:
        pickle.dump(model, handle)
    return {
        "labels": labels,
        "holdout_size": len(test_rows),
        "train_size": len(train_rows),
        **report,
    }


def main() -> None:
    ARTIFACTS.mkdir(parents=True, exist_ok=True)
    topic = fit_and_score("topic_classifier", topic_training(), topic_holdout(), TOPIC_LABELS)
    discourse = fit_and_score("discourse_classifier", discourse_training(), discourse_holdout(), DISCOURSE_LABELS)
    importance_train = importance_rows()
    importance_test = importance_holdout()
    importance = fit_and_score(
        "importance_ranker",
        [(text, str(label)) for text, label in importance_train],
        [(text, str(label)) for text, label in importance_test],
        ["0", "1"],
    )
    payload = {
        "version": "1",
        "note": "Scored on hand-written sentences that were not in the training list. Whisper is a published checkpoint and is not trained in this project.",
        "models": {
            "topic_classifier": topic,
            "discourse_classifier": discourse,
            "importance_ranker": importance,
        },
    }
    (ARTIFACTS / "metrics.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(json.dumps({name: {key: payload["models"][name][key] for key in ("accuracy", "precision", "recall", "f1")} for name in payload["models"]}, indent=2))


if __name__ == "__main__":
    main()
