"""The logic seeds, as they work inside the Harmonizer. Each one pushes on the conclusion in its own way.

A seed gets the state of the turn and gives back pushes, or nothing. tie_break() is asked only when two conclusions are
still standing after the last cycle and no one could be harmed. It names a side with a reason, or says nothing.
"""
from dataclasses import dataclass

from .conclusion import BOTH, FAILS, HOLDS, LIMITS
from .evidence import OBSERVED
from .vault import find

FIRM = (HOLDS, LIMITS, FAILS)


@dataclass
class Push:
    part: str
    key: str
    says: str
    by: str
    why: str = ""
    rests_on: tuple = ()
    stake: str = "missing"
    drop: str = ""           # key of something in that part to take out again


def holding(s) -> list:
    """The groups the present answer rests on."""
    return s.settled.standing_against if s.top.stance == FAILS else s.settled.standing_for


def facts_under(groups) -> set:
    return {r for g in groups for r in g.rests_on}


def a_priori(s, seed):
    if s.top.stance == BOTH and s.settled.why.startswith("The same facts"):
        both = facts_under(s.settled.standing_for) & facts_under(s.settled.standing_against)
        said = "; ".join(s.facts[f].says for f in sorted(both))
        yield Push("ask", "a_priori", f"What exactly is meant by the claim, since this can be read both ways: {said}",
                   "A Priori", "It can't be both true and false in the same sense.", tuple(sorted(both)))


def a_posteriori(s, seed):
    if s.top.stance in FIRM and not any(s.facts[f].kind in OBSERVED for f in facts_under(holding(s))):
        yield Push("limits", "a_posteriori", "Nobody has seen or checked what this rests on.", "A Posteriori",
                   "A claim about the world needs something observed.", tuple(sorted(facts_under(holding(s)))))


def deductive(s, seed):
    weak = [g for g in holding(s) if g.kind == "figured out"]
    if s.top.stance in FIRM and weak and len(weak) == len(holding(s)):
        yield Push("limits", "deductive", "This was worked out, not shown, so it is only as good as what it was worked "
                   "out from.", "Deductive", "A conclusion can't be firmer than its premises.",
                   tuple(sorted(facts_under(weak))))


def inductive(s, seed):
    need = find(seed, "pattern_threshold") or find(seed, "minimum_observations")
    under = facts_under(holding(s))
    if s.deciding or s.top.stance not in (HOLDS, LIMITS) or not isinstance(need, int) or len(under) >= need:
        return
    yield Push("limits", "inductive", f"It rests on {len(under)} separate fact{'s' * (len(under) != 1)}, which is too "
               "few to call a pattern.", "Inductive", f"The seed asks for at least {need}.", tuple(sorted(under)))


def intuitive(s, seed):
    if s.remember is None:
        return
    for case in s.remember(s.case()) or []:
        if case.get("went_badly") and case.get("what") and case.get("alike"):
            yield Push("cautions", f"intuitive:{case['what']}", f"This is like a case that went badly: {case['what']}",
                       "Intuitive", str(case["alike"]))


def formal(s, seed):
    """Checks the Harmonizer itself: the answer she holds has to follow from what is standing."""
    if s.top.stance != s.settled.stance:
        yield Push("restate", "formal", s.settled.stance, "Formal", "The answer has to follow from what stands.")


def monotonic(s, seed):
    """Checks the Harmonizer itself: nothing that was found may drop out of the conclusion without a reason."""
    for g in s.groups:
        if g.side != "none" and not s.top.has(g.id) and g.id not in s.released:
            yield Push("return", g.id, g.says, "Monotonic", "This was found, and nothing has answered it.")


def nonmonotonic(s, seed):
    """A claim that lost its support is taken back. That is not the same as the opposite being shown."""
    if s.top.stance == FAILS and not s.deciding:
        yield Push("limits", "nonmonotonic", "This takes the claim back. It doesn't prove the opposite, and something "
                   "new could change it.", "Nonmonotonic", s.settled.why,
                   tuple(sorted(facts_under(s.settled.standing_against))))


def ockham(s, seed):
    """An 'if' that would only repeat what already stands is an extra assumption."""
    side = {FAILS: "against", HOLDS: "for", LIMITS: "for"}.get(s.top.stance)
    for g in s.settled.ifs:
        if g.side == side and s.top.has(g.id) and g.id not in s.released and not any(f.harm for f in g.findings):
            yield Push("release", g.id, g.says, "Ockham", "The answer already stands without this guess.", g.rests_on)


def paradoxes(s, seed):
    """An answer that keeps going back and forth is not settling."""
    if len(s.history) >= 3 and s.history[-1] == s.history[-3] != s.history[-2]:
        yield Push("cautions", "paradoxes", "The answer kept going back and forth between two positions.", "Paradoxes",
                   f"It moved between '{s.history[-2]}' and '{s.history[-1]}'.")


def hedonic(s, seed):
    """Looks at what each affected party would go through. No headcount decides anything: the seed file's extent
    thresholds are deliberately not used."""
    for h in s.harms():
        yield Push("cautions", f"hedonic:{h['who']}:{h['what']}",
                   f"What {h['who']} would go through has to be weighed for its own sake: {h['what']}", "Hedonic")


def proverbs(s, seed):
    if s.action and not s.action.get("can_be_undone") and not s.action.get("asked_someone"):
        yield Push("ask", "proverbs", f"Who else should be asked first, since this can't be undone: {s.action['what']}",
                   "Proverbs", "Seek counsel before what can't be taken back.")


WORK = {"A Priori": a_priori, "A Posteriori": a_posteriori, "Deductive": deductive, "Inductive": inductive,
        "Intuitive": intuitive, "Formal": formal, "Monotonic": monotonic, "Nonmonotonic": nonmonotonic,
        "Ockham": ockham, "Paradoxes": paradoxes, "Hedonic": hedonic, "Proverbs": proverbs}


def _one_side(pro: bool, con: bool):
    return "for" if pro and not con else "against" if con and not pro else None


def tie_break(name: str, s, seed):
    """Returns (side, reason) or None. None means this seed has nothing to say about the tie."""
    pro, con = facts_under(s.settled.standing_for), facts_under(s.settled.standing_against)
    side = reason = None
    if name == "A Posteriori":
        side = _one_side(*(any(s.facts[f].kind in OBSERVED for f in x) for x in (pro, con)))
        reason = "Only that side rests on something seen or checked."
    elif name == "Deductive":
        side = _one_side(*(all(g.kind != "figured out" for g in x) for x in
                           (s.settled.standing_for, s.settled.standing_against)))
        reason = "The other side needs something that was only worked out."
    elif name == "Inductive":
        need = find(seed, "pattern_threshold") or find(seed, "minimum_observations")
        if isinstance(need, int):
            side = _one_side(*(sum(s.facts[f].kind in OBSERVED for f in x) >= need for x in (pro, con)))
            reason = f"Only that side has the {need} separate observations the seed asks for."
    elif name == "Ockham":
        # Fewest assumptions: one side needs everything the other does, and more.
        side = "for" if pro < con else "against" if con < pro else None
        reason = "The other side needs everything this one does, and more."
    elif name == "Proverbs" and s.action and not s.action.get("can_be_undone"):
        side, reason = "against", "It can't be undone, and waiting can."
    return (side, reason) if side else None
