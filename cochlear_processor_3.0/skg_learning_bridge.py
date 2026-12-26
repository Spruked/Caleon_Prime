import time
from typing import Dict, List, Optional

import numpy as np

from phonemes import PHONEME_FREQUENCY, phonemes
from skg_perceptual_filter import SKGPerceptualFilter, SpeakerKnowledgeGraph


class SKGLearningBridge:
    """
    Turns each listen into permanent knowledge.

    Mastery is how often she got a sound (or a speaker) right on the FIRST hearing.
    It goes up when she hears well and down when she mishears. She does not learn
    from words she is still unsure of.
    """

    START = 0.5

    def __init__(self, skg: SpeakerKnowledgeGraph, processor: SKGPerceptualFilter):
        self.skg = skg
        self.processor = processor

    def _move(self, old: float, observed: float) -> float:
        rate = float(self.skg.data["caleon_hearing_profile"]["learning_rate"])
        return round(old + rate * (observed - old), 6)

    def learn(self, words: List[Dict], corrections: List[Dict], speaker_id: Optional[str], topic: str,
              dominant_frequency: Optional[float] = None, save: bool = True):
        sure = [w for w in words if not w["doubted"]]
        right: Dict[str, int] = {}
        wrong: Dict[str, int] = {}
        for w in sure:
            if not w["corrected"]:
                for p in phonemes(w["text"]):
                    right[p] = right.get(p, 0) + 1
        settled = []
        for c in corrections:
            span = words[c["position"]:c["position"] + c["length"]]
            if any(w["doubted"] for w in span):
                continue
            settled.append(c)
            for pair in c["phonemes"]:
                if pair["actual"]:
                    wrong[pair["actual"]] = wrong.get(pair["actual"], 0) + 1

        self._update_phoneme_mastery(right, wrong, settled, topic)
        heard_right = sum(not w["corrected"] for w in sure)
        if speaker_id and sure:
            self._update_speaker_profile(speaker_id, heard_right / len(sure), settled, dominant_frequency)
        for c in settled:
            self._log_correction({**c, "speaker": speaker_id, "context": topic})
        if save:
            self.skg._save_skg()

    def _update_phoneme_mastery(self, right, wrong, corrections, topic):
        store = self.skg.data["phoneme_mastery"]
        for p in sorted(set(right) | set(wrong)):
            m = store.setdefault(p, {"phoneme": p, "frequency_range": float(PHONEME_FREQUENCY[p]),
                                     "mastery_score": self.START, "times_met": 0, "times_missed": 0,
                                     "mishearing_history": [], "corrective_patterns": []})
            r, w = right.get(p, 0), wrong.get(p, 0)
            m["mastery_score"] = self._move(m["mastery_score"], r / (r + w))
            m["times_met"] = m.get("times_met", 0) + r + w
            m["times_missed"] = m.get("times_missed", 0) + w
        for c in corrections:
            for pair in c["phonemes"]:
                if not pair["actual"]:
                    continue
                m = store[pair["actual"]]
                m["mishearing_history"] = (m["mishearing_history"] + [{
                    "timestamp": time.time(), "misheard_as": pair["heard_as"] or "(missed)", "context": topic,
                    "confidence_before": c["confidence_before"]}])[-50:]
                pattern = self._derive_corrective_pattern(pair["actual"])
                if pattern not in m["corrective_patterns"]:
                    m["corrective_patterns"].append(pattern)

    def _update_speaker_profile(self, speaker_id, accuracy, corrections, dominant_frequency):
        p = self.skg.data["speaker_acoustic_profiles"].setdefault(speaker_id, {
            "speaker_id": speaker_id, "dominant_frequency": None, "mastery_score": self.START,
            "recordings_heard": 0, "common_mishearings": {}})
        p["mastery_score"] = self._move(p["mastery_score"], accuracy)
        p["recordings_heard"] = p.get("recordings_heard", 0) + 1
        if dominant_frequency:
            old = p.get("dominant_frequency")
            p["dominant_frequency"] = round(self._move(old, dominant_frequency) if old else dominant_frequency, 1)
        for c in corrections:
            for pair in c["phonemes"]:
                key = f'{pair["actual"] or "(nothing)"}_as_{pair["heard_as"] or "(missed)"}'
                p["common_mishearings"][key] = p["common_mishearings"].get(key, 0) + 1

    def _derive_corrective_pattern(self, phoneme: str) -> str:
        """How her own voice can make this sound clearer for a listener."""
        if phoneme in ("ay", "ey", "iy", "ih", "eh", "ae"):
            return "increase_formant_f2"
        if PHONEME_FREQUENCY[phoneme] >= 3000:
            return "enhance_high_freq"
        return "general_clarity_boost"

    def _log_correction(self, correction: Dict):
        memory = self.skg.data["correction_memory"]
        memory["total_corrections"] = memory.get("total_corrections", 0) + 1
        memory["last_100_corrections"] = (memory["last_100_corrections"]
                                          + [{"timestamp": time.time(), **correction}])[-100:]

    def get_mastery_report(self) -> Dict:
        """None means she has nothing to report yet."""
        ph = {k: v["mastery_score"] for k, v in self.skg.data["phoneme_mastery"].items()}
        sp = {k: v["mastery_score"] for k, v in self.skg.data["speaker_acoustic_profiles"].items()}
        return {"phoneme_mastery": ph, "speaker_mastery": sp,
                "context_mastery": {k: v["mastery_score"] for k, v in self.skg.data["context_mastery"].items()},
                "difficult_phonemes": self.processor.difficult_phonemes(),
                "total_corrections": self.skg.data["correction_memory"].get("total_corrections", 0),
                "avg_phoneme_mastery": float(np.mean(list(ph.values()))) if ph else None,
                "avg_speaker_mastery": float(np.mean(list(sp.values()))) if sp else None}
