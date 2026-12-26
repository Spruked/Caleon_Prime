"""
phonemes.py - which sounds were confused, taken from a real pronouncing dictionary.

Uses the CMU Pronouncing Dictionary. A word that is not in it returns no phonemes;
nothing is guessed.

The frequencies are approximate centres of energy for each sound in adult speech
(vowels: second formant). They say where to listen harder, not what was measured.
"""
from __future__ import annotations

import difflib
import re
from functools import lru_cache
from typing import List, Tuple

import cmudict

PHONEME_FREQUENCY = {
    "iy": 2290, "ih": 1990, "eh": 1840, "ae": 1720, "aa": 1090, "ao": 840, "uh": 1020,
    "uw": 870, "ah": 1190, "er": 1350, "ay": 1800, "ey": 2100, "oy": 1300, "aw": 1200, "ow": 900,
    "s": 6000, "z": 5500, "sh": 3000, "zh": 2700, "ch": 3000, "jh": 2700, "f": 5000, "v": 3000,
    "th": 4000, "dh": 2500, "hh": 1500, "p": 1000, "b": 700, "t": 4000, "d": 2700, "k": 2000,
    "g": 1700, "m": 250, "n": 300, "ng": 300, "l": 1200, "r": 1300, "w": 700, "y": 2200,
}


@lru_cache(maxsize=1)
def _dictionary():
    return cmudict.dict()


def normalize(word: str) -> str:
    return re.sub(r"[^a-z0-9']", "", word.lower().replace("\u2019", "'")).strip("'")


def phonemes(word: str) -> List[str]:
    entry = _dictionary().get(normalize(word))
    return [re.sub(r"\d", "", p).lower() for p in entry[0]] if entry else []


def confused_phonemes(heard: str, actual: str) -> List[Tuple[str, str]]:
    """Pairs of (actual sound, what it was heard as). An empty string means missed or added."""
    a = [p for w in actual.split() for p in phonemes(w)]
    h = [p for w in heard.split() for p in phonemes(w)]
    if not a and not h:
        return []
    pairs = []
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, h, autojunk=False).get_opcodes():
        if tag == "equal":
            continue
        left, right = a[i1:i2], h[j1:j2]
        for k in range(max(len(left), len(right))):
            pairs.append((left[k] if k < len(left) else "", right[k] if k < len(right) else ""))
    return pairs
