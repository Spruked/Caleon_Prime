"""
Works out what she can be sure of, by comparing two listens to the same recording.

    first hearing    through her human-like ear (she can mishear here, on purpose)
    second listen    the untouched recording

She may doubt any word. She never swaps one for a guess: the final words are always
words Whisper heard in the untouched recording, and the first hearing is kept beside them.
"""
from __future__ import annotations

import difflib
import re
from typing import Dict, List, Optional, Tuple

from phonemes import confused_phonemes, normalize

# One of these can turn a sentence around, so they are held to a higher standard.
NEGATIONS = {"not", "no", "never", "none", "nothing", "nobody", "neither", "nor", "without", "cannot"}
NUMBERS = {"zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten",
           "eleven", "twelve", "thirteen", "fourteen", "fifteen", "sixteen", "seventeen", "eighteen",
           "nineteen", "twenty", "thirty", "forty", "fifty", "sixty", "seventy", "eighty", "ninety",
           "hundred", "thousand", "million", "billion", "half", "quarter"}


def is_critical(word: str) -> bool:
    w = normalize(word)
    return w in NEGATIONS or w.endswith("n't") or w in NUMBERS or bool(re.search(r"\d", w))


def _mean(words) -> Optional[float]:
    return round(sum(w.confidence for w in words) / len(words), 4) if words else None


class CognitiveInferenceEngine:

    def __init__(self, confidence_threshold: float = 0.6, critical_threshold: float = 0.8):
        self.confidence_threshold = confidence_threshold
        self.critical_threshold = critical_threshold

    def process_with_inference(self, first, second) -> Tuple[List[Dict], List[Dict]]:
        """Returns (every final word with its doubt, every place the two listens differed)."""
        a = [normalize(w.text) for w in first.words]
        b = [normalize(w.text) for w in second.words]
        judged = [self._judge(i, w) for i, w in enumerate(second.words)]
        corrections: List[Dict] = []

        for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
            heard, actual = first.words[i1:i2], second.words[j1:j2]
            if tag == "equal":
                for k, w in enumerate(heard):
                    judged[j1 + k]["first_heard"] = w.text
                    judged[j1 + k]["first_confidence"] = round(w.confidence, 4)
                continue
            heard_text = " ".join(w.text for w in heard)
            actual_text = " ".join(w.text for w in actual)
            critical = any(is_critical(w.text) for w in (*heard, *actual))
            corrections.append({
                "original": heard_text,
                "inferred": actual_text,
                "kind": {"replace": "misheard", "insert": "missed", "delete": "heard_extra"}[tag],
                "position": j1,
                "length": j2 - j1,
                "critical": critical,
                "confidence_before": _mean(heard),
                "confidence_after": _mean(actual),
                "phonemes": [{"actual": x, "heard_as": y} for x, y in confused_phonemes(heard_text, actual_text)],
            })
            for word in judged[j1:j2]:
                word["first_heard"] = heard_text
                word["first_confidence"] = _mean(heard)
                word["corrected"] = True
            # A difference over a critical word is only settled if the clean listen was sure.
            if critical:
                near = judged[j1:j2] or judged[max(0, j1 - 1):j1 + 1]
                for word in near:
                    if word["confidence"] < 0.9:
                        word["doubted"] = word["must_ask"] = True
        return judged, corrections

    def _judge(self, position: int, w) -> Dict:
        critical = is_critical(w.text)
        limit = self.critical_threshold if critical else self.confidence_threshold
        doubted = w.confidence < limit
        return {"position": position, "text": w.text, "start": round(w.start, 3), "end": round(w.end, 3),
                "confidence": round(w.confidence, 4), "critical": critical, "doubted": doubted,
                "must_ask": doubted and critical, "corrected": False, "first_heard": "", "first_confidence": None}

    def clarifying_question(self, words: List[Dict], corrections: List[Dict]) -> Optional[str]:
        """What she should ask before anyone reasons on this. None if she is sure enough."""
        if not words:
            return None
        asked = [w for w in words if w["must_ask"]]
        if asked:
            p = asked[0]["position"]
            lo, hi = max(0, p - 2), min(len(words), p + 3)
            phrase = " ".join(w["text"] for w in words[lo:hi]).strip(" .,?!")
            for c in corrections:
                start, end = c["position"], c["position"] + c["length"]
                if c["critical"] and start - 1 <= p <= max(end - 1, start):
                    lo, hi = max(0, start - 2), min(len(words), end + 2)
                    phrase = " ".join(w["text"] for w in words[lo:hi]).strip(" .,?!")
                    other = " ".join([w["text"] for w in words[lo:start]] + ([c["original"]] if c["original"] else [])
                                     + [w["text"] for w in words[end:hi]]).strip(" .,?!")
                    if normalize(other.replace(" ", "")) != normalize(phrase.replace(" ", "")):
                        return f'Did you say "{phrase}", or "{other}"?'
            return f'I want to be sure I heard you. Did you say "{phrase}"?'
        if sum(w["doubted"] for w in words) * 3 > len(words):
            return "I didn't catch that clearly. Could you say it again?"
        return None
