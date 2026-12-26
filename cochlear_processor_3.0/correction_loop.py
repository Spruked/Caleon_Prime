from typing import Callable, Dict, List, Optional


class RealtimeCorrectionLoop:
    """
    The moment she realizes she misheard.

    Her correction is something she can say. It is kept apart from the transcript, so
    her words are never mixed in with what the person said.
    """

    PHRASES = [
        "Sorry, I first heard {wrong}. It was {right}.",
        "No, wait. {right}, not {wrong}.",
        "I'm hearing that as {right}. I first heard {wrong}.",
        "Correction: {right}, not {wrong}.",
    ]

    def __init__(self, processor):
        self.processor = processor
        self._turn = 0

    def monitor_and_correct(self, corrections: List[Dict],
                            on_correction: Optional[Callable[[str, str], None]] = None) -> List[str]:
        """Reports every correction. None are skipped."""
        spoken = []
        for c in corrections:
            spoken.append(self._generate_correction_phrase(c))
            if on_correction:
                on_correction(c["original"], c["inferred"])
        return spoken

    def _generate_correction_phrase(self, c: Dict) -> str:
        wrong, right = f'"{c["original"]}"', f'"{c["inferred"]}"'
        if c["kind"] == "missed":
            return f"I missed {right} the first time."
        if c["kind"] == "heard_extra":
            return f"I thought I heard {wrong}, but it wasn't there."
        phrase = self.PHRASES[self._turn % len(self.PHRASES)].format(wrong=wrong, right=right)
        self._turn += 1
        return phrase
