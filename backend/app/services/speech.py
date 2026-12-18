from __future__ import annotations

import re
import subprocess
import wave
from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from pathlib import Path

import numpy as np

_whisper_model = None
_whisper_name: str | None = None


@dataclass
class SpokenChunk:
    start: float
    end: float
    text: str
    confidence: float | None


_SKIP_HINT = {
    "a",
    "an",
    "the",
    "and",
    "or",
    "of",
    "on",
    "in",
    "to",
    "for",
    "with",
    "using",
    "from",
    "this",
    "that",
    "video",
    "audio",
    "file",
    "basic",
    "projects",
    "project",
    "h264",
    "h265",
    "720p",
    "1080p",
    "480p",
    "mp4",
    "mkv",
    "mov",
    "webm",
    "wav",
    "m4a",
}


def vocabulary_hint(*labels: str) -> str | None:
    """Terms from the title and file name, in the style of a Whisper prompt.

    The speech model uses these as hotwords so part numbers and product names
    in the file name are preferred over similar-sounding guesses.
    """
    tokens: list[str] = []
    for label in labels:
        text = re.sub(r"\.[A-Za-z0-9]{2,4}$", "", label.strip())
        text = re.sub(r"[()\[\],.+_]+", " ", text).replace("-", " ")
        tokens.extend(re.findall(r"[A-Za-z0-9]+", text))
    phrases: list[str] = []
    seen: set[str] = set()
    index = 0
    while index < len(tokens) and len(phrases) < 12:
        token = tokens[index]
        key = token.lower()
        if key in _SKIP_HINT or len(key) < 2:
            index += 1
            continue
        phrase = token
        if any(char.isdigit() for char in token) and index + 1 < len(tokens):
            nxt = tokens[index + 1]
            if nxt.lower() not in _SKIP_HINT and not any(char.isdigit() for char in nxt):
                phrase = f"{token} {nxt}"
                index += 1
        folded = phrase.lower()
        if folded not in seen:
            seen.add(folded)
            phrases.append(phrase)
        index += 1
    if not phrases:
        return None
    return ", ".join(phrases)


def extract_wav(source: Path, dest: Path) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    command = ["ffmpeg", "-y", "-i", str(source), "-ac", "1", "-ar", "16000", "-vn", str(dest)]
    result = subprocess.run(command, capture_output=True, text=True, check=False)
    if result.returncode != 0 or not dest.exists():
        detail = (result.stderr or "ffmpeg could not read this file.").strip().splitlines()
        raise RuntimeError(detail[-1] if detail else "ffmpeg could not read this file.")


def _decode_wav(input_file, sampling_rate: int = 16000, split_stereo: bool = False):
    del split_stereo
    with wave.open(str(input_file), "rb") as handle:
        rate = handle.getframerate()
        channels = handle.getnchannels()
        width = handle.getsampwidth()
        raw = handle.readframes(handle.getnframes())
    if width != 2 or not raw:
        return np.zeros(0, dtype=np.float32)
    audio = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
    if channels > 1:
        audio = audio.reshape(-1, channels).mean(axis=1)
    if rate != sampling_rate and audio.size > 1:
        target = max(1, int(audio.size * sampling_rate / rate))
        positions = np.linspace(0, audio.size - 1, target)
        audio = np.interp(positions, np.arange(audio.size), audio).astype(np.float32)
    return np.ascontiguousarray(audio, dtype=np.float32)


def load_whisper():
    global _whisper_model, _whisper_name
    import os
    import sys
    import types

    from app.core.config import get_settings

    settings = get_settings()
    if _whisper_model is not None and _whisper_name == settings.whisper_model:
        return _whisper_model
    sys.modules.setdefault("av", types.ModuleType("av"))
    import faster_whisper.transcribe as whisper_transcribe
    from faster_whisper.transcribe import WhisperModel

    whisper_transcribe.decode_audio = _decode_wav
    threads = settings.whisper_threads if settings.whisper_threads > 0 else min(4, os.cpu_count() or 4)
    _whisper_model = WhisperModel(
        settings.whisper_model,
        device="cpu",
        compute_type=settings.whisper_compute_type,
        cpu_threads=threads,
    )
    _whisper_name = settings.whisper_model
    return _whisper_model


def audio_pieces(path: Path, seconds: int) -> Iterator[tuple[float, np.ndarray]]:
    """Read a 16-bit mono WAV piece by piece, yielding (start time, audio).

    Each piece ends at the quietest moment in its last few seconds, so a cut
    lands in a pause instead of the middle of a word. Only one piece is in
    memory at a time, which keeps memory flat for long recordings.
    """
    with wave.open(str(path), "rb") as handle:
        if handle.getsampwidth() != 2 or handle.getnchannels() != 1:
            raise RuntimeError("Audio must be 16-bit mono to be read in pieces.")
        rate = handle.getframerate()
        total = handle.getnframes()
        size = max(1, seconds) * rate
        search = min(10 * rate, size // 4)
        step = max(1, rate // 10)
        position = 0
        while position < total:
            handle.setpos(position)
            count = min(size, total - position)
            samples = np.frombuffer(handle.readframes(count), dtype=np.int16)
            if position + count < total and search >= step:
                tail = samples[-search:].astype(np.float32)
                frames = tail[: tail.size // step * step].reshape(-1, step)
                quietest = int(np.argmin((frames**2).mean(axis=1)))
                count = count - search + quietest * step + step // 2
                samples = samples[:count]
            yield position / rate, samples.astype(np.float32) / 32768.0
            position += count


def transcribe(path: Path, hint: str | None = None) -> tuple[str | None, list[SpokenChunk]]:
    """Transcribe, dropping silence, repeats, and lines the model itself marks as unsure.

    `hint` is a short vocabulary list (title and file name). It is passed as both the
    first-window prompt and as hotwords, the same idea Meetily uses for a Whisper prompt.
    """
    from app.core.config import get_settings

    model = load_whisper()
    prompt = hint.strip()[:240] if hint and hint.strip() else None
    piece_seconds = get_settings().whisper_piece_seconds
    sources: Iterable[tuple[float, str | np.ndarray]] = (
        audio_pieces(path, piece_seconds) if piece_seconds > 0 else [(0.0, str(path))]
    )
    chunks: list[SpokenChunk] = []
    previous = ""
    language: str | None = None
    detected: str | None = None
    for offset, audio in sources:
        segments, info = model.transcribe(
            audio,
            language=language,
            beam_size=1,
            best_of=1,
            temperature=0.0,
            condition_on_previous_text=False,
            vad_filter=True,
            vad_parameters={"min_silence_duration_ms": 500},
            initial_prompt=prompt,
            hotwords=prompt,
        )
        detected = detected or getattr(info, "language", None)
        spoken = False
        for segment in segments:
            if float(getattr(segment, "no_speech_prob", 0.0) or 0.0) > 0.9:
                continue
            logprob = getattr(segment, "avg_logprob", None)
            if float(getattr(segment, "compression_ratio", 0.0) or 0.0) > 2.4:
                continue
            text = " ".join(segment.text.split())
            if not text or text.lower() == previous:
                continue
            previous = text.lower()
            spoken = True
            confidence = None if logprob is None else float(max(0.0, min(1.0, 1.0 + float(logprob))))
            chunks.append(
                SpokenChunk(offset + float(segment.start), offset + float(segment.end), text, confidence)
            )
        # Later pieces reuse the language of the first piece that had speech,
        # so one recording is not transcribed as two different languages.
        if language is None and spoken:
            language = getattr(info, "language", None)
    return language or detected, chunks


def release_whisper() -> None:
    global _whisper_model, _whisper_name
    _whisper_model = None
    _whisper_name = None


def _slice_features(path: Path, start: float, end: float) -> np.ndarray:
    with wave.open(str(path), "rb") as handle:
        rate = handle.getframerate()
        width = handle.getsampwidth()
        start_frame = int(max(0.0, start) * rate)
        count = max(1, int(max(0.05, end - start) * rate))
        last = max(0, handle.getnframes() - 1)
        handle.setpos(min(start_frame, last))
        raw = handle.readframes(count)
    if width != 2 or len(raw) < 4:
        return np.zeros(6, dtype=np.float32)
    audio = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
    if audio.size < 32:
        return np.zeros(6, dtype=np.float32)
    window = audio[: min(audio.size, rate)]
    spectrum = np.abs(np.fft.rfft(window))
    freqs = np.fft.rfftfreq(window.size, 1 / rate)
    centroid = float(np.sum(freqs * spectrum) / (np.sum(spectrum) + 1e-8))
    energy = float(np.mean(audio**2))
    crossings = float(np.mean(np.abs(np.diff(np.signbit(audio).astype(np.float32)))))
    edges = np.linspace(0, spectrum.size, 5).astype(int)
    bands = [float(np.log1p(np.mean(spectrum[left:right] ** 2))) for left, right in zip(edges[:-1], edges[1:], strict=True)]
    return np.array([energy, crossings, centroid / rate, *bands[:3]], dtype=np.float32)


def assign_speakers(path: Path, chunks: list[SpokenChunk]) -> list[int]:
    if len(chunks) < 4:
        return [0] * len(chunks)
    features = np.vstack([_slice_features(path, chunk.start, chunk.end) for chunk in chunks])
    features = (features - features.mean(axis=0)) / (features.std(axis=0) + 1e-6)
    best_score = 0.45
    best_labels = np.zeros(len(chunks), dtype=int)
    for clusters in (2, 3):
        if len(chunks) <= clusters:
            continue
        labels = _kmeans(features, clusters)
        if len(set(labels.tolist())) < 2:
            continue
        score = _silhouette(features, labels)
        if score > best_score:
            best_score = score
            best_labels = labels
    return [int(label) for label in best_labels]


def _kmeans(features: np.ndarray, clusters: int) -> np.ndarray:
    rng = np.random.default_rng(0)
    centers = features[rng.choice(features.shape[0], size=clusters, replace=False)].copy()
    labels = np.zeros(features.shape[0], dtype=int)
    for _step in range(15):
        distances = ((features[:, None, :] - centers[None, :, :]) ** 2).sum(axis=2)
        labels = distances.argmin(axis=1)
        for index in range(clusters):
            members = features[labels == index]
            if len(members):
                centers[index] = members.mean(axis=0)
    return labels


def _silhouette(features: np.ndarray, labels: np.ndarray) -> float:
    scores: list[float] = []
    for index, row in enumerate(features):
        own = features[labels == labels[index]]
        others = features[labels != labels[index]]
        if len(own) < 2 or len(others) == 0:
            continue
        own_distance = float(np.mean(np.linalg.norm(own - row, axis=1)))
        other_distance = float(np.min([np.mean(np.linalg.norm(features[labels == label] - row, axis=1)) for label in set(labels.tolist()) if label != labels[index]]))
        denom = max(own_distance, other_distance)
        if denom:
            scores.append((other_distance - own_distance) / denom)
    return float(np.mean(scores)) if scores else 0.0
