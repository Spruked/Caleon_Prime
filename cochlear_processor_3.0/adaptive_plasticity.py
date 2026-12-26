from typing import Dict, List


class AdaptivePlasticityEngine:
    """
    Learns which subjects she hears well and which are hard for her.
    Kept in her hearing memory, so it survives restarts.

    Sounds and speakers are learned in skg_learning_bridge.py.
    """

    START = 0.5

    def __init__(self, processor):
        self.skg = processor.skg

    def log_experience(self, topic: str, words: List[Dict]):
        sure = [w for w in words if not w["doubted"]]
        if not sure:
            return
        accuracy = sum(not w["corrected"] for w in sure) / len(sure)
        rate = float(self.skg.data["caleon_hearing_profile"]["learning_rate"])
        m = self.skg.data["context_mastery"].setdefault(
            topic, {"mastery_score": self.START, "recordings_heard": 0, "words_doubted": 0, "words_heard": 0})
        m["mastery_score"] = round(m["mastery_score"] + rate * (accuracy - m["mastery_score"]), 6)
        m["recordings_heard"] += 1
        m["words_heard"] += len(words)
        m["words_doubted"] += len(words) - len(sure)

    def mastery(self, topic: str) -> float:
        return self.skg.data["context_mastery"].get(topic, {}).get("mastery_score", self.START)
