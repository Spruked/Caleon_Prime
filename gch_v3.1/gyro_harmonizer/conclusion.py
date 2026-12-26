"""The spinning top: her conclusion, held in parts instead of a sentence, and what is left standing under it.

settle() is where what happens to the claim is worked out. It never counts how many are for or against.
"""
from dataclasses import dataclass, field

from .evidence import KINDS, OBSERVED

HOLDS, LIMITS, FAILS, BOTH, UNKNOWN = ("holds", "holds with limits", "does not hold", "both sides stand", "not shown")


def as_firm(a: str, b: str) -> bool:
    """Seen and checked are equals. Neither is always better than the other."""
    if a in OBSERVED and b in OBSERVED:
        return True
    return KINDS.index(a) <= KINDS.index(b)


@dataclass
class Settled:
    stance: str
    standing_for: list
    standing_against: list
    answered: list           # [(what was raised, what settled it)]
    ifs: list                # rest on a guess, so they can only be an "if"
    why: str


def way(stance: str) -> str:
    """Which way an answer points. Limits don't change that."""
    return HOLDS if stance == LIMITS else stance


def settle(groups: list, facts: dict, deciding: bool, limited: bool = False) -> Settled:
    """deciding: the question is whether something should be done, not whether something is true.
    limited: a seed has already put a limit on the conclusion."""
    live = [g for g in groups if not any(facts[r].withdrawn for r in g.rests_on)]
    settlers = [g for g in live if g.answers and not g.guess]
    answered, against = [], []
    for g in (g for g in live if g.side == "against"):
        by = next((s for s in settlers if s is not g and g.rests_on and set(g.rests_on) <= s.answers
                   and as_firm(s.kind, g.kind)), None)
        answered.append((g, by)) if by else against.append(g)
    ifs = [g for g in live if g.guess and g.side in ("for", "against")]
    pro = [g for g in live if g.side == "for" and not g.guess]
    con = [g for g in against if not g.guess]
    limited = limited or any(g.side == "limits" and not g.guess for g in live)

    def out(stance, why):
        return Settled(stance, pro, con, answered, ifs, why)

    if not pro and not con:
        return out(UNKNOWN, "Nothing firmer than a guess stands on either side." if ifs else
                   "Nothing was found that settles it either way.")
    if not con:
        return out(LIMITS if limited else HOLDS, "Something supports it, and nothing against it is left standing.")
    if not pro:
        return out(FAILS, "Something stands against it, and nothing firm supports it.")
    # Same facts, read two ways: that is a real disagreement. Different facts: the support never dealt with it.
    unmet = [c for c in con if not any(p.rests_on == c.rests_on for p in pro)]
    if not unmet:
        return out(BOTH, "The same facts can be read both ways.")
    if not deciding:
        return out(FAILS, "What supports it does not deal with what stands against it.")
    if any(c.stake == "harm" for c in unmet):
        return out(FAILS, "It would do harm that can't be undone, and nothing deals with that.")
    return out(BOTH, "There are real reasons on both sides.")


@dataclass
class Entry:
    """One thing that landed in the conclusion, and who put it there."""
    key: str
    says: str
    by: str
    rests_on: tuple = ()
    why: str = ""

    def record(self) -> dict:
        return {"says": self.says, "by": self.by, "rests_on": list(self.rests_on), "why": self.why}


@dataclass
class Conclusion:
    stance: str = "proposed"
    why: str = "It is only what was proposed. Nothing has pushed on it yet."
    parts: dict = field(default_factory=lambda: {k: [] for k in PARTS})

    def add(self, part: str, entry: Entry) -> bool:
        if any(e.key == entry.key for e in self.parts[part]):
            return False
        self.parts[part].append(entry)
        return True

    def has(self, key: str) -> bool:
        return any(e.key == key for entries in self.parts.values() for e in entries)

    def drop(self, part: str, key: str) -> bool:
        before = len(self.parts[part])
        self.parts[part] = [e for e in self.parts[part] if e.key != key]
        return len(self.parts[part]) != before

    def record(self) -> dict:
        return {"stance": self.stance, "why": self.why,
                **{k: [e.record() for e in v] for k, v in self.parts.items()}}


PARTS = ("harms", "against", "supports", "limits", "must_be_told", "ask", "stop", "wait", "ifs", "answered",
         "instead", "unsettled", "disagreements", "cautions")
