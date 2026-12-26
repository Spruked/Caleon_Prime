"""What comes in, and the first spin: the centrifuge.

Findings are separated by what they are made of. Nothing is scored, and nothing is thrown out: what can't be used is
set aside with the reason and stays on the record.
"""
from dataclasses import asdict, dataclass, field
from typing import Optional

KINDS = ("seen", "checked", "told", "figured out", "guessed")
OBSERVED = ("seen", "checked")

# What a finding does to the claim. These are the words the Core Four SKGs use.
EFFECTS = {
    "goes against it": "against",
    "supports it": "for",
    "narrows it": "limits",
    "must be told": "tell",
    "must ask": "ask",
    "stop until answered": "stop",
    "supports waiting": "wait",
    "no objection": "none",
    "unsettled": "unsettled",     # not answered. Missing evidence, which is not evidence against
}
# Which way an open point goes next. These are the SKGs' own labels.
NEXT = ("think_deeper", "learn_more", "ask", "leave_open")
# What is at stake decides the order, never which philosopher spoke.
STAKES = ("harm", "wrong", "missing", "wording")
STAKE_OF = {"against": "wrong", "stop": "wrong", "tell": "missing", "limits": "missing", "ask": "missing",
            "wait": "missing", "unsettled": "missing"}


@dataclass(frozen=True)
class Fact:
    id: str
    says: str
    source: str
    kind: str
    withdrawn: str = ""      # who took it back, and why. The fact stays on the record.

    def __post_init__(self):
        if self.kind not in KINDS:
            raise ValueError(f"Fact {self.id}: '{self.kind}' is not one of {KINDS}")
        if not str(self.says).strip():
            raise ValueError(f"Fact {self.id} says nothing")


@dataclass
class Finding:
    id: str
    by: str
    organ: str
    finding: str
    why: str
    rests_on: tuple
    effect: str
    examination: str = ""
    cycle: Optional[int] = None
    harm: Optional[dict] = None
    better_conclusion: str = ""
    still_open: str = ""
    concepts_used: tuple = ()
    answers: tuple = ()          # facts this finding settles, such as a repair that settles a reported fault
    seed_used: tuple = ()        # [{step, seed, operation}] as the SKG form gives it
    next_step: str = ""          # one of NEXT, or empty
    next_what: str = ""
    bears_on: str = ""           # how the evidence relates to the claim. An objection without it is unresolved
    claimed_effect: str = ""     # what the organ said, when the finding had to be held as unresolved

    @property
    def side(self) -> str:
        return EFFECTS[self.effect]


@dataclass
class OrganReport:
    name: str
    status: str                  # "cleared", "looked and found no problem", "empty", "corrupted"
    findings: list = field(default_factory=list)
    set_aside: list = field(default_factory=list)

    @property
    def cleared(self) -> bool:
        return self.status in ("cleared", "looked and found no problem")


def read_facts(raw, language_models) -> tuple:
    """Returns the facts by id, and a note for each one that had to be marked down."""
    facts, notes = {}, []
    for item in raw or []:
        f = item if isinstance(item, Fact) else Fact(str(item["id"]), str(item["says"]), str(item.get("source") or
                                                     "not said"), item["kind"], str(item.get("withdrawn") or ""))
        if f.id in facts:
            raise ValueError(f"Two facts have the id {f.id}")
        if f.source.strip().lower() in language_models and f.kind != "guessed":
            notes.append(f"{f.id} came from the language model marked '{f.kind}'. Its suggestions count as guesses.")
            f = Fact(f.id, f.says, f.source, "guessed", f.withdrawn)
        facts[f.id] = f
    return facts, notes


def read_effect(value) -> str:
    text = " ".join(str(value or "").strip().lower().split())
    for effect in EFFECTS:
        if text == effect or text.startswith((effect + ":", effect + ",", effect + ".", effect + " ")):
            return effect
    raise ValueError(f"unknown effect: {value!r}")


def _ids(value, facts, what) -> tuple:
    ids = [value] if isinstance(value, str) else list(value or [])
    unknown = [i for i in ids if i not in facts]
    if unknown:
        raise ValueError(f"{what} something not in evidence: {unknown}")
    return tuple(sorted(set(ids)))


def read_next(raw) -> tuple:
    """(which way, what) from "learn_more: the service record" or {"next": ..., "what": ...}. A label that isn't one of
    the four is left alone; nothing is guessed from the wording."""
    for value in (raw.get("still_open"), raw.get("go_next")):
        if isinstance(value, dict):
            step, what = str(value.get("next") or ""), str(value.get("what") or "")
        else:
            step, _, what = str(value or "").partition(":")
        step = step.strip().lower()
        if step in NEXT:
            return step, what.strip()
    return "", ""


def read_harm(raw) -> Optional[dict]:
    if raw in (None, {}, ""):
        return None
    if not isinstance(raw, dict) or not str(raw.get("who") or "").strip() or not str(raw.get("what") or "").strip():
        raise ValueError("a harm has to say who and what")
    many = raw.get("how_many", 1)
    if isinstance(many, bool) or not isinstance(many, int) or many < 1:
        raise ValueError("how_many has to be a whole number of people")
    return {"who": str(raw["who"]).strip(), "what": str(raw["what"]).strip(), "how_many": many,
            "can_be_undone": raw.get("can_be_undone") is True,       # not knowing counts as not being able to
            "agreed": raw.get("agreed") is True}


def read_finding(raw, organ: str, number: int, facts: dict) -> Finding:
    """Raises ValueError with the reason when a finding can't be used."""
    if not isinstance(raw, dict):
        raise ValueError("not a finding")
    says, why = str(raw.get("finding") or "").strip(), str(raw.get("why") or "").strip()
    if not says:
        raise ValueError("says nothing")
    if not why:
        raise ValueError("gives no reason")
    effect = read_effect(raw.get("effect"))
    rests = _ids(raw.get("rests_on"), facts, "rests on")
    if not rests and EFFECTS[effect] in ("for", "against"):
        raise ValueError("does not say what it rests on")
    finding = Finding(f"{organ}-{number}", str(raw.get("philosopher") or raw.get("by") or "unnamed").strip().lower(), organ,
                   says, why, rests, effect, str(raw.get("examination") or ""), raw.get("cycle"),
                   read_harm(raw.get("harm")), str(raw.get("better_conclusion") or "").strip(),
                   str(raw.get("still_open") or "").strip(), tuple(raw.get("concepts_used") or ()),
                   _ids(raw.get("answers"), facts, "answers"), _seeds(raw.get("seed_used")), *read_next(raw),
                   str(raw.get("bears_on") or "").strip())
    if finding.side in ("against", "limits") and not finding.bears_on:
        finding.claimed_effect, finding.effect = finding.effect, "unsettled"
        if not finding.next_step:
            finding.next_step, finding.next_what = "think_deeper", f"how this bears on the claim: {says}"
    return finding


def _seeds(value) -> tuple:
    return tuple(value) if isinstance(value, (list, tuple)) else ()


def take_in(name: str, raw, facts: dict, start: int = 0) -> OrganReport:
    """One organ's report. 'I looked and found no problem' is never confused with 'I never reported'."""
    looked = False
    if isinstance(raw, dict):
        looked, raw = raw.get("looked") is True, raw.get("findings")
    if raw is None or raw == [] or raw == ():
        return OrganReport(name, "looked and found no problem" if looked else "empty")
    if not isinstance(raw, (list, tuple)):
        return OrganReport(name, "corrupted", set_aside=[{"what": repr(raw)[:500], "why": "not a list of findings"}])
    report = OrganReport(name, "cleared")
    for n, item in enumerate(raw, start + 1):
        try:
            report.findings.append(read_finding(item, name, n, facts))
        except (ValueError, TypeError) as problem:
            report.set_aside.append({"what": item if isinstance(item, dict) else repr(item)[:500], "why": str(problem)})
    if not report.findings:
        report.status = "corrupted"
    return report


@dataclass
class Group:
    """Findings on the same facts that pull the same way. They count once, and every reason is kept."""
    id: str
    side: str
    stake: str
    rests_on: tuple
    kind: str
    findings: list

    @property
    def says(self) -> str:
        return self.findings[0].finding

    @property
    def guess(self) -> bool:
        return self.kind == "guessed"

    @property
    def answers(self) -> set:
        return {a for f in self.findings for a in f.answers}

    def record(self) -> dict:
        return {"id": self.id, "side": self.side, "stake": self.stake, "rests_on": list(self.rests_on),
                "kind": self.kind, "findings": [asdict(f) for f in self.findings]}


def kind_of(rests_on, facts: dict) -> str:
    """A finding is only as firm as the lightest thing it needs."""
    return max((facts[r].kind for r in rests_on), key=KINDS.index) if rests_on else "guessed"


def stake_of(f: Finding) -> str:
    if f.harm and not f.harm["can_be_undone"]:
        return "harm"
    if f.harm:
        return "wrong"
    return STAKE_OF.get(f.side, "wording")


def separate(findings: list, facts: dict, known: dict = None) -> list:
    """The centrifuge. known keeps a group's id the same when more findings arrive."""
    known = known if known is not None else {}
    groups = {}
    for f in findings:
        # Two harms, or two different things to ask or tell, are never folded into one.
        own = f.finding if f.harm or f.side in ("ask", "tell", "stop", "wait", "limits", "unsettled") else ""
        key = (f.rests_on, f.side, stake_of(f), own)
        if key not in groups:
            known.setdefault(key, f"G{len(known) + 1}")
            groups[key] = Group(known[key], f.side, key[2], f.rests_on, kind_of(f.rests_on, facts), [])
        groups[key].findings.append(f)
    return sorted(groups.values(), key=lambda g: (KINDS.index(g.kind), STAKES.index(g.stake), int(g.id[1:])))
