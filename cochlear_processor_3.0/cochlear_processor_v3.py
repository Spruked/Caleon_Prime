# cochlear_processor_v3.py
"""
Caleon's hearing.

    recording -> her human-like ear -> Whisper -> FIRST HEARING   (she can mishear)
    recording -------------------------> Whisper -> SECOND LISTEN  (the untouched audio)
    both -> what she is sure of, what she doubts, what she got wrong -> memory

Rules this file keeps:
  * No made-up words, scores or audio. If something is missing it raises an error.
  * The final words come only from the untouched recording.
  * She may doubt a word. She never swaps one silently.
  * Both hearings are kept in every trace. Nothing is overwritten.
"""
import copy
import os
import time
import uuid
from typing import Callable, Dict, Iterable, Iterator, List, Optional, Tuple, Union

import numpy as np

from adaptive_plasticity import AdaptivePlasticityEngine
from cognitive_inference import CognitiveInferenceEngine
from correction_loop import RealtimeCorrectionLoop
from phonemes import confused_phonemes, normalize
from skg_learning_bridge import SKGLearningBridge
from skg_perceptual_filter import SKGPerceptualFilter, SpeakerKnowledgeGraph
from transcribe import SAMPLE_RATE, Hearing, asr_transcribe
from vault_writer import HearingVault

SILENCE_RMS = 1e-4


class CochlearProcessorV3:
    """Human-like audio processing with mishearing, doubt, correction and learning."""

    def __init__(self, skg_path: Optional[str] = None, vault: Optional[HearingVault] = None,
                 transcriber: Optional[Callable[[np.ndarray, int], Hearing]] = None, seed: Optional[int] = None):
        self.skg = SpeakerKnowledgeGraph(skg_path)
        self.perceptual_filter = SKGPerceptualFilter(self.skg, SAMPLE_RATE, seed)
        self.cognitive_engine = CognitiveInferenceEngine()
        self.correction_loop = RealtimeCorrectionLoop(self)
        self.learning_bridge = SKGLearningBridge(self.skg, self.perceptual_filter)
        self.plasticity_engine = AdaptivePlasticityEngine(self)
        self.vault = vault or HearingVault()
        self.transcriber = transcriber or asr_transcribe
        self.correction_callbacks: List[Callable[[str, str], None]] = []

    # ------------------------------------------------------------- listening

    def process_audio_human_like(self, audio: Union[str, os.PathLike, np.ndarray], context: Optional[Dict] = None,
                                 speaker_id: Optional[str] = None, sample_rate: int = SAMPLE_RATE,
                                 turn_id: Optional[str] = None) -> Dict:
        """
        audio       a file path, or samples with their sample_rate
        context     {"topic": ..., "text": what has been said so far}
        turn_id     the ID of the whole cognitive turn, so this hearing can be tied to it
        """
        context = dict(context or {})
        clean, source = self._load_audio(audio, sample_rate)
        if self._is_silent(clean):
            return self._finish(clean, source, context, speaker_id, turn_id, "silence",
                                Hearing("", no_speech_probability=1.0), Hearing("", no_speech_probability=1.0),
                                None, learn=False)
        filtered, report = self.perceptual_filter.apply_perceptual_filter(clean, context, speaker_id)
        first = self.transcriber(filtered, SAMPLE_RATE)
        second = self.transcriber(clean, SAMPLE_RATE)
        return self._finish(clean, source, context, speaker_id, turn_id, "human_like", first, second, report)

    def _finish(self, clean, source, context, speaker_id, turn_id, mode, first, second, report, learn=True) -> Dict:
        words, corrections = self.cognitive_engine.process_with_inference(first, second)
        spoken = self.correction_loop.monitor_and_correct(corrections, self._notify)
        question = self.cognitive_engine.clarifying_question(words, corrections)
        topic = str(context.get("topic") or "general")
        if learn and words:
            self.plasticity_engine.log_experience(topic, words)
            self.learning_bridge.learn(words, corrections, speaker_id, topic, self._dominant_frequency(clean))

        before = [c["confidence_before"] for c in corrections if c["confidence_before"] is not None]
        after = [c["confidence_after"] for c in corrections if c["confidence_after"] is not None]
        trace = {
            "trace_id": str(uuid.uuid4()),
            "turn_id": turn_id,
            "event": "hearing",
            "timestamp": time.time(),
            "processor": "cochlear_v3_human_like",
            "mode": mode,
            "audio_path": source,
            "duration_seconds": round(clean.size / SAMPLE_RATE, 3),
            "speaker_id": speaker_id,
            "transcription": {
                "original": first.text,
                "corrected": second.text,
                "corrections": corrections,
                "words": words,
                "confidence": round(float(np.mean([w["confidence"] for w in words])), 4) if words else None,
                "confidence_before": round(float(np.mean(before)), 4) if before else None,
                "confidence_after": round(float(np.mean(after)), 4) if after else None,
                "language": second.language,
            },
            "nothing_heard": not words,
            "doubted_words": [w["position"] for w in words if w["doubted"]],
            "needs_clarification": question is not None,
            "clarifying_question": question,
            "spoken_corrections": spoken,
            "hearings": {"first": first.to_dict(), "second": second.to_dict()},
            "perceptual": report,
            "context": context,
        }
        return self.vault.write(trace)

    # ------------------------------------------------------ asking the person

    def resolve_doubt(self, trace: Dict, position: int, actual: str, length: int = 1) -> Dict:
        """
        The person told her what they really said. This writes a new record that points
        back to the first one, and learns from it. The first record is not changed.
        """
        words = copy.deepcopy(trace["transcription"]["words"])
        if length < 1 or position < 0 or position + length > len(words):
            raise IndexError("That position is not in this transcript")
        old = words[position:position + length]
        heard = " ".join(w["text"] for w in old)
        actual = actual.strip()
        was_right = normalize(heard.replace(" ", "")) == normalize(actual.replace(" ", ""))
        tokens = actual.split()
        confirmed = [{**old[0], "text": t, "start": old[0]["start"], "end": old[-1]["end"], "confidence": 1.0,
                      "doubted": False, "must_ask": False, "corrected": not was_right, "first_heard": heard,
                      "confirmed_by_person": True} for t in tokens]
        final = words[:position] + confirmed + words[position + length:]
        for i, w in enumerate(final):
            w["position"] = i
        corrections = [] if was_right else [{
            "original": heard, "inferred": actual, "kind": "misheard" if tokens else "heard_extra",
            "position": 0, "length": len(tokens), "critical": any(w["critical"] for w in old),
            "confidence_before": round(float(np.mean([w["confidence"] for w in old])), 4), "confidence_after": 1.0,
            "phonemes": [{"actual": a, "heard_as": h} for a, h in confused_phonemes(heard, actual)]}]
        topic = str(trace["context"].get("topic") or "general")
        self.learning_bridge.learn(confirmed, corrections, trace["speaker_id"], topic)
        still = [w for w in final if w["must_ask"]]
        return self.vault.write({
            "trace_id": str(uuid.uuid4()), "turn_id": trace.get("turn_id"), "event": "clarification",
            "timestamp": time.time(), "processor": "cochlear_v3_human_like", "clarifies": trace["trace_id"],
            "speaker_id": trace["speaker_id"], "context": trace["context"],
            "she_heard": heard, "person_said": actual, "she_was_right": was_right,
            "transcription": {"original": trace["transcription"]["corrected"],
                              "corrected": " ".join(w["text"] for w in final if w["text"]),
                              "corrections": corrections, "words": final},
            "doubted_words": [w["position"] for w in final if w["doubted"]],
            "needs_clarification": bool(still),
            "clarifying_question": self.cognitive_engine.clarifying_question(final, []) if still else None,
        })

    # -------------------------------------------------------------- reporting

    def add_correction_callback(self, callback: Callable[[str, str], None]):
        """Called with (what she first heard, what it was) for every correction."""
        self.correction_callbacks.append(callback)

    def _notify(self, wrong: str, right: str):
        for callback in self.correction_callbacks:
            callback(wrong, right)

    def get_learning_summary(self) -> Dict:
        m = self.learning_bridge.get_mastery_report()
        return {"total_corrections_processed": m.pop("total_corrections"), **m}

    # ------------------------------------------------------------------ audio

    def _load_audio(self, audio, sample_rate) -> Tuple[np.ndarray, Optional[str]]:
        import librosa
        if isinstance(audio, (str, os.PathLike)):
            path = os.fspath(audio)
            if not os.path.isfile(path):
                raise FileNotFoundError(f"No recording at {path}")
            samples, _ = librosa.load(path, sr=SAMPLE_RATE, mono=True)
            return samples.astype(np.float32), path
        samples = np.asarray(audio)
        if np.issubdtype(samples.dtype, np.integer):
            samples = samples.astype(np.float32) / float(np.iinfo(samples.dtype).max)
        samples = samples.astype(np.float32)
        if samples.ndim > 1:
            samples = samples.mean(axis=int(np.argmin(samples.shape)))
        if not np.all(np.isfinite(samples)):
            raise ValueError("The audio has invalid samples in it")
        if sample_rate != SAMPLE_RATE:
            samples = librosa.resample(samples, orig_sr=sample_rate, target_sr=SAMPLE_RATE)
        return samples, None

    @staticmethod
    def _is_silent(audio: np.ndarray) -> bool:
        return audio.size == 0 or float(np.sqrt(np.mean(np.square(audio)))) < SILENCE_RMS

    @staticmethod
    def _dominant_frequency(audio: np.ndarray) -> Optional[float]:
        """Where this voice carries most of its energy, measured from the recording."""
        if audio.size < 512:
            return None
        power = np.abs(np.fft.rfft(audio)) ** 2
        freqs = np.fft.rfftfreq(audio.size, 1 / SAMPLE_RATE)
        band = (freqs >= 80) & (freqs <= 7500)
        total = power[band].sum()
        return float((freqs[band] * power[band]).sum() / total) if total > 0 else None


class FastCochlearProcessor(CochlearProcessorV3):
    """
    For live audio. Splits a stream where the speaker pauses.

    When she knows the speaker and the subject well, she listens once instead of twice.
    If that one listen leaves her in doubt, she goes back and does the full process.
    """

    FAMILIAR = 0.8

    def process_chunked(self, audio_stream: Iterable[np.ndarray], sample_rate: int = SAMPLE_RATE,
                        context: Optional[Dict] = None, speaker_id: Optional[str] = None,
                        turn_id: Optional[str] = None, pause_seconds: float = 0.6,
                        max_seconds: float = 28.0) -> Iterator[Dict]:
        for utterance in self._utterances(audio_stream, sample_rate, pause_seconds, max_seconds):
            yield self.process_utterance(utterance, context, speaker_id, sample_rate, turn_id)

    def process_utterance(self, audio, context=None, speaker_id=None, sample_rate=SAMPLE_RATE, turn_id=None) -> Dict:
        context = dict(context or {})
        if not self._should_use_fast_path(context, speaker_id):
            return self.process_audio_human_like(audio, context, speaker_id, sample_rate, turn_id)
        clean, source = self._load_audio(audio, sample_rate)
        if self._is_silent(clean):
            return self.process_audio_human_like(audio, context, speaker_id, sample_rate, turn_id)
        only = self.transcriber(clean, SAMPLE_RATE)
        words, _ = self.cognitive_engine.process_with_inference(only, only)
        if any(w["doubted"] for w in words):
            return self.process_audio_human_like(audio, context, speaker_id, sample_rate, turn_id)
        # One listen cannot measure how well she hears, so nothing is learned from it.
        return self._finish(clean, source, context, speaker_id, turn_id, "fast", only, only, None, learn=False)

    def _should_use_fast_path(self, context: Dict, speaker_id: Optional[str]) -> bool:
        speaker = self.skg.data["speaker_acoustic_profiles"].get(speaker_id, {}).get("mastery_score", 0.0)
        topic = str(context.get("topic") or "general")
        return speaker > self.FAMILIAR and self.plasticity_engine.mastery(topic) > self.FAMILIAR

    @staticmethod
    def _utterances(stream, rate, pause_seconds, max_seconds) -> Iterator[np.ndarray]:
        frame = max(1, int(rate * 0.03))
        pending = np.zeros(0, dtype=np.float32)
        voiced: List[np.ndarray] = []
        lead = np.zeros(0, dtype=np.float32)
        quiet, floor = 0, None
        pause_frames, max_frames = int(pause_seconds / 0.03), int(max_seconds / 0.03)
        for chunk in stream:
            chunk = np.asarray(chunk)
            if np.issubdtype(chunk.dtype, np.integer):
                chunk = chunk.astype(np.float32) / float(np.iinfo(chunk.dtype).max)
            pending = np.concatenate([pending, chunk.astype(np.float32).ravel()])
            while pending.size >= frame:
                f, pending = pending[:frame], pending[frame:]
                level = float(np.sqrt(np.mean(f * f)))
                floor = level if floor is None else min(level, floor * 1.02 + 1e-6)
                loud = level > max(0.004, floor * 3)
                if voiced:
                    voiced.append(f)
                    quiet = 0 if loud else quiet + 1
                    if quiet >= pause_frames or len(voiced) >= max_frames:
                        yield np.concatenate(voiced)
                        voiced, quiet, lead = [], 0, np.zeros(0, dtype=np.float32)
                elif loud:
                    voiced, quiet = [lead, f], 0
                else:
                    lead = np.concatenate([lead, f])[-int(rate * 0.3):]
        if voiced:
            yield np.concatenate(voiced + [pending])


class HumanHearingProfile:
    """Preset profiles for different human hearing conditions."""

    PROFILES = {
        "young_adult": {"attention_level": 0.9, "frequency_sensitivity": "full_range", "confidence": 0.6},
        "distracted": {"attention_level": 0.4, "frequency_sensitivity": "reduced_high_freq", "confidence": 0.6},
        "hearing_impaired": {"attention_level": 0.7, "frequency_sensitivity": "sloping_loss", "confidence": 0.7},
        "expert_listener": {"attention_level": 0.95, "frequency_sensitivity": "enhanced_midrange", "confidence": 0.6},
    }

    # Sensitivity multipliers by frequency (Hz)
    SHAPES = {
        "full_range": {},
        "reduced_high_freq": {5000: 0.7, 10000: 0.5, 15000: 0.5, 20000: 0.5},
        "sloping_loss": {2000: 0.35, 5000: 0.05, 10000: 0.02, 15000: 0.01, 20000: 0.01},
        "enhanced_midrange": {500: 1.2, 2000: 1.15, 5000: 1.1},
    }

    @classmethod
    def apply_profile(cls, processor: CochlearProcessorV3, profile_name: str):
        from perceptual_filter import BASELINE_SENSITIVITY
        profile = cls.PROFILES[profile_name]
        pf = processor.perceptual_filter
        shape = cls.SHAPES[profile["frequency_sensitivity"]]
        pf.baseline_attention = profile["attention_level"]
        pf.baseline_sensitivity = {f: s * shape.get(f, 1.0) for f, s in BASELINE_SENSITIVITY.items()}
        pf.reset_state()
        processor.cognitive_engine.confidence_threshold = profile["confidence"]


def main():
    import argparse
    import json
    import sys
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="Let Caleon listen to a recording.")
    parser.add_argument("recording")
    parser.add_argument("--speaker")
    parser.add_argument("--topic", default="general")
    parser.add_argument("--profile", choices=sorted(HumanHearingProfile.PROFILES))
    parser.add_argument("--full", action="store_true", help="print the whole trace")
    args = parser.parse_args()
    processor = CochlearProcessorV3()
    if args.profile:
        HumanHearingProfile.apply_profile(processor, args.profile)
    trace = processor.process_audio_human_like(args.recording, {"topic": args.topic}, args.speaker)
    if args.full:
        print(json.dumps(trace, indent=2, ensure_ascii=False))
        return
    t = trace["transcription"]
    print("First heard: ", t["original"] or "(nothing)")
    print("Really said: ", t["corrected"] or "(nothing)")
    for line in trace["spoken_corrections"]:
        print("Correction:  ", line)
    doubts = [f'{w["text"]} ({w["confidence"]:.0%})' for w in t["words"] if w["doubted"]]
    print("Not sure of: ", ", ".join(doubts) or "nothing")
    if trace["clarifying_question"]:
        print("She asks:    ", trace["clarifying_question"])


if __name__ == "__main__":
    main()
