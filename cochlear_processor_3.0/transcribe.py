"""
transcribe.py - the Whisper connection.

Turns audio into words, with Whisper's own probability for every word.
Nothing here is simulated. If Whisper is not installed, this raises an error
instead of returning made-up text.

Settings (environment variables):
    COCHLEAR_WHISPER_BACKEND   "openai-whisper" (default) or "faster-whisper"
    COCHLEAR_WHISPER_MODEL     tiny.en, base.en (default), small.en, medium.en, large-v3 ...
    COCHLEAR_WHISPER_DEVICE    cpu, cuda, or empty to let Whisper choose
"""
from __future__ import annotations

import os
import threading
from dataclasses import asdict, dataclass, field
from typing import Dict, List, Optional

import numpy as np

SAMPLE_RATE = 16000

# Whisper's published rule for "nobody was speaking".
NO_SPEECH_THRESHOLD = 0.6
LOGPROB_THRESHOLD = -1.0


class WhisperUnavailable(RuntimeError):
    """Whisper is not installed or its model could not be loaded."""


@dataclass
class Word:
    text: str
    start: float
    end: float
    confidence: float


@dataclass
class Hearing:
    """One listen to one recording."""
    text: str
    words: List[Word] = field(default_factory=list)
    language: str = "unknown"
    no_speech_probability: float = 0.0

    def to_dict(self) -> Dict:
        return asdict(self)


def _join_pieces(pieces) -> List[Word]:
    """
    Whisper can split one word into pieces ("$15" + ",500"). A piece with no space in
    front belongs to the word before it. The joined word is only as sure as its weakest piece.
    """
    words: List[Word] = []
    for text, start, end, probability in pieces:
        if words and text and not text[0].isspace():
            last = words[-1]
            words[-1] = Word(last.text + text.rstrip(), last.start, float(end), min(last.confidence, float(probability)))
        elif text.strip():
            words.append(Word(text.strip(), float(start), float(end), float(probability)))
    return words


class WhisperTranscriber:
    """Loads Whisper once and reuses it."""

    def __init__(self, model: Optional[str] = None, backend: Optional[str] = None,
                 device: Optional[str] = None, language: Optional[str] = "en"):
        self.model_name = model or os.environ.get("COCHLEAR_WHISPER_MODEL", "base.en")
        self.backend = backend or os.environ.get("COCHLEAR_WHISPER_BACKEND", "openai-whisper")
        self.device = device or os.environ.get("COCHLEAR_WHISPER_DEVICE") or None
        self.language = language
        self._model = None
        self._lock = threading.Lock()
        if self.backend not in ("openai-whisper", "faster-whisper"):
            raise ValueError(f"Unknown Whisper backend: {self.backend}")

    def load(self):
        with self._lock:
            if self._model is not None:
                return self._model
            try:
                if self.backend == "openai-whisper":
                    import whisper
                    self._model = whisper.load_model(self.model_name, device=self.device)
                else:
                    from faster_whisper import WhisperModel
                    self._model = WhisperModel(self.model_name, device=self.device or "auto")
            except Exception as exc:
                raise WhisperUnavailable(
                    f"Could not load Whisper model '{self.model_name}' with {self.backend}: {exc}"
                ) from exc
            return self._model

    def listen(self, audio: np.ndarray, sample_rate: int = SAMPLE_RATE) -> Hearing:
        if sample_rate != SAMPLE_RATE:
            raise ValueError(f"Whisper needs {SAMPLE_RATE} Hz audio, got {sample_rate}")
        audio = np.ascontiguousarray(audio, dtype=np.float32)
        if audio.size == 0:
            return Hearing(text="", no_speech_probability=1.0)
        model = self.load()
        with self._lock:
            if self.backend == "openai-whisper":
                segments, language = self._openai(model, audio)
            else:
                segments, language = self._faster(model, audio)

        words: List[Word] = []
        silence = 0.0
        for seg in segments:
            silence = max(silence, seg["no_speech"])
            if seg["no_speech"] > NO_SPEECH_THRESHOLD and seg["logprob"] < LOGPROB_THRESHOLD:
                continue
            words.extend(w for w in seg["words"] if w.text)
        return Hearing(" ".join(w.text for w in words), words, language or "unknown", silence)

    def _openai(self, model, audio):
        result = model.transcribe(
            audio, word_timestamps=True, temperature=0.0, language=self.language,
            condition_on_previous_text=False, fp16=str(model.device).startswith("cuda"),
        )
        return [{
            "no_speech": float(s.get("no_speech_prob", 0.0)),
            "logprob": float(s.get("avg_logprob", 0.0)),
            "words": _join_pieces((w["word"], w["start"], w["end"], w["probability"]) for w in s.get("words", [])),
        } for s in result["segments"]], result.get("language")

    def _faster(self, model, audio):
        segments, info = model.transcribe(
            audio, word_timestamps=True, temperature=0.0, language=self.language,
            condition_on_previous_text=False,
        )
        return [{
            "no_speech": float(s.no_speech_prob),
            "logprob": float(s.avg_logprob),
            "words": _join_pieces((w.word, w.start, w.end, w.probability) for w in (s.words or [])),
        } for s in segments], info.language


_shared: Optional[WhisperTranscriber] = None


def asr_transcribe(audio: np.ndarray, sample_rate: int = SAMPLE_RATE) -> Hearing:
    """Transcribe with one shared Whisper model."""
    global _shared
    if _shared is None:
        _shared = WhisperTranscriber()
    return _shared.listen(audio, sample_rate)
