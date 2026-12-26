"""What comes in, and the first spin: the centrifuge.

Findings are sorted by what kind of thing they rest on, never by a score. Nothing is thrown out. What cannot be
used is set aside and stays on the record.
"""
import re
from dataclasses import asdict, dataclass, field
from typing import Optional

# Heaviest first. The order is the meaning; there are no weights.
KINDS = ("seen", "checked", "told", "figured out", "guessed")

# What a finding does to the claim it examined. These are the words the Core Four SKGs use.
EFFECTS = {
    "goes against it": "against",
    "supports it": "for",
    "narrows it": "limits",
    "must be told": "tell",
    "stop until answered": "stop",
    "must ask": "ask",
    "supports waiting": "neutral",
    "no objection": "neutral",
}

# Order of findings: what is at stake decides, never which philosopher spoke.
STAKES = ("harm", "wrong", "missing", "wording")
STAKE_OF = {"against": "wrong", "stop": "wrong", "tell": "missing", "limits": "missing", "ask": "missing"}


def heavier(a: str, b: str) -> bool:
    return KINDS.index(a) < KINDS.index(b)


def plain(text: str) -> str:
    """For comparing wording only: case, spacing and punctuation do not matter."""
    return " ".join(re.findall(r"[a-z0-9]+", str(text).lower().replace("'", "").replace("\u2019", "")))


def sentences(text: str) -> list:
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+", text.strip()) if s.strip()]


@dataclass(frozen=True)
class Fact:
    id: str
    says: str
    source: str          # who or what it came from
    kind: str            # one of KINDS

    def __post_init__(self):
        if self.kind not in KINDS:
            raise ValueError(f"Fact {self.id}: '{self.kind}' is not one of {KINDS}")
        if not str(self.says).strip():
            raise ValueError(f"Fact {self.id} says nothing")


@dataclass
class Finding:
    id: str
    by: str                      # philosopher, advisor or check
    organ: str
    finding: str
    why: str
    rests_on: tuple
    effect: str
    examination: str = ""
    cycle: Optional[int] = None
    harm: Optional[dict] = None  # {"who", "what", "can_be_undone"}
    better_conclusion: str = ""
    still_open: str = ""

    @property
    def side(self) -> str:
        return EFFECTS.get(self.effect, "neutral")


@dataclass
class OrganReport:
    name: str
    status: str                  # "cleared", "looked and found no problem", "empty", "corrupted"
    findings: list = field(default_factory=list)
    set_aside: list = field(default_factory=list)

    @property
    def cleared(self) -> bool:
        return self.status in ("cleared", "looked and found no problem")


def read_effect(text) -> Optional[str]:
    text = plain(text)
    for effect in EFFECTS:
        if text.startswith(effect):
            return effect
    return "no objection" if text.startswith(("unsettled", "left open")) else None


def read_finding(raw, organ: str, number: int, facts: dict) -> Finding:
    """Raises ValueError with the reason when a finding cannot be used."""
    if not isinstance(raw, dict):
        raise ValueError("not a finding")
    says, why = str(raw.get("finding") or "").strip(), str(raw.get("why") or "").strip()
    if not says or says.startswith("<"):
        raise ValueError("says nothing")
    if not why or why.startswith("<"):
        raise ValueError("gives no reason")
    effect = read_effect(raw.get("effect") or "")
    if effect is None:
        raise ValueError(f"unknown effect: {raw.get('effect')!r}")
    rests = raw.get("rests_on") or []
    rests = [rests] if isinstance(rests, str) else list(rests)
    unknown = [r for r in rests if r not in facts]
    if unknown:
        raise ValueError(f"rests on something not in evidence: {unknown}")
    if not rests and EFFECTS[effect] in ("for", "against"):
        raise ValueError("does not say what it rests on")
    return Finding(id=f"{organ}-{number}", by=str(raw.get("philosopher") or raw.get("by") or "unnamed"), organ=organ,
                   finding=says, why=why, rests_on=tuple(sorted(set(rests))), effect=effect,
                   examination=str(raw.get("examination") or ""), cycle=raw.get("cycle"), harm=read_harm(raw.get("harm")),
                   better_conclusion=str(raw.get("better_conclusion") or ""), still_open=str(raw.get("still_open") or ""))


def read_harm(raw) -> Optional[dict]:
    if not isinstance(raw, dict) or any(not str(raw.get(k) or "").strip() or str(raw[k]).strip().startswith("<")
                                        for k in ("who", "what")):
        return None
    # Not knowing whether it can be undone is treated as not being able to.
    return {"who": str(raw["who"]).strip(), "what": str(raw["what"]).strip(),
            "can_be_undone": raw.get("can_be_undone") is True}


def take_in(name: str, raw, facts: dict) -> OrganReport:
    """One organ's report. 'I looked and found no problem' is never confused with 'I never reported'."""
    if raw is None:
        return OrganReport(name, "empty")
    if isinstance(raw, dict):
        looked = raw.get("looked") is True
        raw = raw.get("findings")
    else:
        looked = False
    if raw == [] or raw is None:
        return OrganReport(name, "looked and found no problem" if looked else "empty")
    if not isinstance(raw, (list, tuple)):
        return OrganReport(name, "corrupted", set_aside=[{"what": repr(raw)[:500], "why": "not a list of findings"}])
    report = OrganReport(name, "cleared")
    for n, item in enumerate(raw, 1):
        try:
            report.findings.append(read_finding(item, name, n, facts))
        except (ValueError, TypeError) as problem:
            report.set_aside.append({"what": item if isinstance(item, dict) else repr(item)[:500], "why": str(problem)})
    if not report.findings:
        report.status = "corrupted"
    return report


@dataclass
class Group:
    """Findings that rest on the same facts and pull the same way. They count once; every reason is kept."""
    id: str
    side: str
    stake: str
    rests_on: tuple
    kind: str
    findings: list

    @property
    def says(self) -> str:
        return self.findings[0].finding

    def harms(self) -> list:
        return [f.harm for f in self.findings if f.harm]

    def record(self) -> dict:
        return {"id": self.id, "side": self.side, "stake": self.stake, "rests_on": list(self.rests_on),
                "kind": self.kind, "findings": [asdict(f) for f in self.findings]}


def kind_of(rests_on, facts: dict) -> str:
    """A conclusion drawn from facts is only as firm as the lightest one it needs."""
    kinds = [facts[r].kind for r in rests_on]
    return max(kinds, key=KINDS.index) if kinds else "guessed"


def stake_of(finding: Finding) -> str:
    if finding.harm and not finding.harm["can_be_undone"]:
        return "harm"
    if finding.harm:
        return "missing" if finding.side not in ("against", "stop") else "wrong"
    return STAKE_OF.get(finding.side, "wording")


def separate(findings: list, facts: dict) -> list:
    """The centrifuge. Returns groups, heaviest layer first."""
    groups = {}
    for f in findings:
        key = (f.rests_on, f.side, stake_of(f))
        if key not in groups:
            groups[key] = Group("", f.side, key[2], f.rests_on, kind_of(f.rests_on, facts), [])
        groups[key].findings.append(f)
    ordered = sorted(groups.values(), key=lambda g: (KINDS.index(g.kind), STAKES.index(g.stake), g.side, g.rests_on))
    for n, g in enumerate(ordered, 1):
        g.id = f"G{n}"
    return ordered
