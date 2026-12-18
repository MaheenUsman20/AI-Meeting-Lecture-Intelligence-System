import re

_SENTENCE = re.compile(r"(?<=[.!?])\s+")
_NAME_STOP = {
    "The",
    "This",
    "That",
    "Please",
    "Action",
    "We",
    "They",
    "Speaker",
    "Monday",
    "Tuesday",
    "Wednesday",
    "Thursday",
    "Friday",
    "Saturday",
    "Sunday",
    "Today",
    "Tomorrow",
    "By",
    "A",
    "An",
    "It",
    "In",
    "On",
}
_ASSIGNEE = re.compile(r"\b([A-Z][a-z]+(?: [A-Z][a-z]+)?)\s+(?:will|should|needs to|must)\b")
_SELF = re.compile(r"\b(I will|I'll|I need to|I must)\b")
_DEADLINE = re.compile(
    r"\b(?:by|before|due|on)\s+"
    r"((?:Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday|tomorrow|next week)"
    r"(?:\s+\d{1,2}(?::\d{2})?\s*(?:am|pm))?|\d{1,2}[/-]\d{1,2}(?:[/-]\d{2,4})?|"
    r"[A-Z][a-z]+ \d{1,2}(?:, \d{4})?)",
    re.IGNORECASE,
)
_DEFINITION = re.compile(
    r"^(.{3,80}?)\s+(?:is defined as|refers to|means)\s+(.{8,})$",
    re.IGNORECASE,
)


def split_sentences(text: str) -> list[str]:
    parts = _SENTENCE.split(text.strip())
    return [part.strip() for part in parts if part.strip()]


def find_assignee(sentence: str, speaker_name: str | None) -> str | None:
    match = _ASSIGNEE.search(sentence)
    if match and match.group(1) not in _NAME_STOP:
        return match.group(1)
    if speaker_name and _SELF.search(sentence):
        return speaker_name
    return None


def find_deadline(sentence: str) -> str | None:
    match = _DEADLINE.search(sentence)
    if match is None:
        return None
    return match.group(1)


def definition_parts(sentence: str) -> tuple[str, str] | None:
    match = _DEFINITION.match(sentence.strip().rstrip("."))
    if match is None:
        return None
    term = match.group(1).strip(" \"'")
    meaning = match.group(2).strip()
    if not term or not meaning:
        return None
    return term, meaning
