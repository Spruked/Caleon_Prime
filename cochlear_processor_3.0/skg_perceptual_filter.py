import json
import os
import re
import tempfile
import time
from typing import Dict, List, Optional, Tuple

import numpy as np
from perceptual_filter import HumanPerceptualFilter

MIN_OBSERVATIONS = 5        # how often she must meet a sound before calling it hard
DIFFICULT_BELOW = 0.7


HERE = os.path.dirname(os.path.abspath(__file__))
SEED_PATH = os.path.join(HERE, "hearing_skg.json")                 # what she starts with, kept in the repo
MEMORY_PATH = os.path.join(HERE, "memory", "hearing_skg.json")     # what she learns, never committed


def default_skg() -> Dict:
    return {
        "caleon_hearing_profile": {
            "instance_id": "caleon_cochlear_primary",
            "attention_baseline": 0.75,
            "frequency_sensitivity_baseline": {},
            "learning_rate": 0.08,
        },
        "phoneme_mastery": {},
        "speaker_acoustic_profiles": {},
        "context_mastery": {},
        "contextual_attention_weights": {},
        "correction_memory": {"total_corrections": 0, "last_100_corrections": []},
    }


class SpeakerKnowledgeGraph:
    """
    Her hearing memory. It survives restarts.
    A new memory starts from hearing_skg.json. The seed itself is never written to.
    """

    def __init__(self, skg_path: Optional[str] = None):
        self.skg_path = skg_path or os.environ.get("COCHLEAR_SKG_PATH", MEMORY_PATH)
        if os.path.abspath(self.skg_path) == SEED_PATH:
            raise ValueError("hearing_skg.json is the seed. Give her memory a different path.")
        self.data = self._load_skg()

    def _load_skg(self) -> Dict:
        data = default_skg()
        source = self.skg_path if os.path.exists(self.skg_path) else SEED_PATH
        if os.path.exists(source):
            # A damaged memory file raises here. It is never replaced with a blank one.
            with open(source, "r", encoding="utf-8") as f:
                stored = json.load(f)
            for key, value in stored.items():
                if isinstance(value, dict) and isinstance(data.get(key), dict):
                    data[key].update(value)
                else:
                    data[key] = value
        return data

    def _save_skg(self):
        """Write to a temporary file, then swap, so a crash cannot leave half a memory."""
        folder = os.path.dirname(os.path.abspath(self.skg_path))
        os.makedirs(folder, exist_ok=True)
        fd, temp = tempfile.mkstemp(dir=folder, prefix=".hearing_skg_", suffix=".tmp")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                json.dump(self.data, f, indent=2, ensure_ascii=False)
                f.flush()
                os.fsync(f.fileno())
            for attempt in range(5):
                try:
                    os.replace(temp, self.skg_path)
                    return
                except PermissionError:          # Windows, if something is reading it
                    if attempt == 4:
                        raise
                    time.sleep(0.1)
        finally:
            if os.path.exists(temp):
                os.unlink(temp)


class SKGPerceptualFilter(HumanPerceptualFilter):
    """Human filter + what she has learned = learned hearing."""

    def __init__(self, skg: SpeakerKnowledgeGraph, sample_rate: int = 16000, seed: Optional[int] = None):
        super().__init__(sample_rate, seed)
        self.skg = skg
        profile = skg.data["caleon_hearing_profile"]
        self.baseline_attention = float(profile["attention_baseline"])
        for freq, value in (profile.get("frequency_sensitivity_baseline") or {}).items():
            self.baseline_sensitivity[int(float(freq))] = float(value)
        self.reset_state()

    def apply_perceptual_filter(self, audio_chunk: np.ndarray, context: Optional[Dict] = None,
                                speaker_id: Optional[str] = None) -> Tuple[np.ndarray, Dict]:
        context = context or {}
        self.reset_state()
        enhancements: List[str] = []

        profile = self.skg.data["speaker_acoustic_profiles"].get(speaker_id) if speaker_id else None
        if profile:
            enhancements += self._apply_speaker_acoustic_profile(profile)
        enhancements += self._apply_contextual_attention_weights(context)

        filtered, report = super().apply_perceptual_filter(audio_chunk)
        filtered, boosted = self._enhance_difficult_phonemes(filtered)
        if boosted:
            enhancements.append("listening_harder_for:" + ",".join(boosted))

        report["skg_enhancements"] = {
            "speaker_profile_applied": speaker_id if profile else None,
            "attention_change": round(self.state.attention_level - self.baseline_attention, 3),
            "applied": enhancements,
        }
        return filtered, report

    def _apply_speaker_acoustic_profile(self, profile: Dict) -> List[str]:
        applied = []
        if profile["mastery_score"] > 0.85:
            self.state.attention_level = min(1.0, self.state.attention_level + 0.1)
            applied.append("familiar_speaker")
        dominant = profile.get("dominant_frequency")
        if dominant:
            for f in self.state.frequency_sensitivity:
                if abs(f - dominant) < 500:
                    self.state.frequency_sensitivity[f] = min(1.2, self.state.frequency_sensitivity[f] * 1.2)
                    applied.append("speaker_frequency_boost")
        return applied

    def _apply_contextual_attention_weights(self, context: Dict) -> List[str]:
        """Whole words only, so "also" no longer sets off the rule for "so"."""
        text = str(context.get("text", "")).lower()
        applied = []
        for name, rule in self.skg.data.get("contextual_attention_weights", {}).items():
            if any(re.search(rf"\b{re.escape(t.lower())}\b", text) for t in rule["triggers"]):
                self.state.attention_level = float(np.clip(self.state.attention_level * rule["weight"], 0.05, 1.0))
                applied.append(f"context:{name}")
        return applied

    def difficult_phonemes(self) -> List[str]:
        """Sounds she has met often enough to know she keeps getting wrong."""
        return sorted(p for p, m in self.skg.data["phoneme_mastery"].items()
                      if m.get("times_met", 0) >= MIN_OBSERVATIONS and m["mastery_score"] < DIFFICULT_BELOW)

    def _enhance_difficult_phonemes(self, audio: np.ndarray) -> Tuple[np.ndarray, List[str]]:
        hard = self.difficult_phonemes()
        if not hard or audio.size < 2:
            return audio, []
        freqs = np.fft.rfftfreq(audio.size, 1 / self.sample_rate)
        gain = np.ones_like(freqs)
        for p in hard:
            m = self.skg.data["phoneme_mastery"][p]
            near = np.abs(freqs - m["frequency_range"]) < 300
            gain[near] = np.maximum(gain[near], 1.5 - m["mastery_score"] * 0.5)
        return np.fft.irfft(np.fft.rfft(audio) * gain, n=audio.size).astype(np.float32), hard
