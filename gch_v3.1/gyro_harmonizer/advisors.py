"""Taleb and Gladwell. They look at every cycle and get the last look before the verdict.

They advise. What they find has to land in the conclusion, but they can never change the answer themselves: everything
they give goes into cautions. Each check belongs to an idea in their own file. Take the idea out of the file and the
check stops.
"""
from .conclusion import FAILS, HOLDS, LIMITS, settle, way
from .evidence import OBSERVED, Group
from .seeds import Push, facts_under, holding
from .vault import terms


def taleb(s, seed):
    ideas = terms(seed)
    if "Antifragility" in ideas and s.top.stance in (HOLDS, LIMITS, FAILS):
        # What does the whole answer hang on? Take each fact away and see if it falls.
        for f in sorted(facts_under(holding(s))):
            left = [g for g in s.standing_groups() if f not in g.rests_on]
            without = settle(left, s.facts, s.deciding).stance
            if way(without) != way(s.top.stance):
                yield Push("cautions", f"taleb:hangs:{f}", f"The whole answer hangs on one thing: {s.facts[f].says}",
                           "Taleb", f"Without it, the answer would be '{without}'. ({ideas['Antifragility']})", (f,))
    if "Skin in the Game" in ideas:
        for h in s.harms():
            if s.action and s.action.get("decided_by") and h["who"] != s.action["decided_by"] and not h["agreed"]:
                yield Push("cautions", f"taleb:skin:{h['who']}",
                           f"{h['who']} would carry the risk, and {s.action['decided_by']} would make the decision.",
                           "Taleb", ideas["Skin in the Game"])
    if "Via Negativa" in ideas and s.action and not s.action.get("can_be_undone"):
        yield Push("cautions", "taleb:negativa", "Not doing it keeps every choice open. Doing it can't be taken back.",
                   "Taleb", ideas["Via Negativa"])


def gladwell(s, seed):
    ideas = terms(seed)
    if "Thin Slicing" in ideas:
        used = facts_under([g for g in s.groups if g.side in ("for", "against")])
        observed = [f for f in used if s.facts[f].kind in OBSERVED]
        if s.top.stance in (HOLDS, LIMITS, FAILS) and len(used) == 1:
            yield Push("cautions", "gladwell:thin", "This was judged from a single fact.", "Gladwell",
                       ideas["Thin Slicing"], tuple(used))
        elif s.top.stance in (HOLDS, LIMITS, FAILS) and not observed:
            yield Push("cautions", "gladwell:thin", "This was judged without anything seen or checked.", "Gladwell",
                       ideas["Thin Slicing"], tuple(sorted(used)))
    if "The Tipping Point" in ideas:
        # Which guess, if it turned out to be right, would turn the answer around?
        for g in s.settled.ifs:
            proven = [Group(x.id, x.side, x.stake, x.rests_on, "checked" if x is g else x.kind, x.findings)
                      for x in s.standing_groups()]
            then = settle(proven, s.facts, s.deciding).stance
            if way(then) != way(s.settled.stance):
                yield Push("cautions", f"gladwell:tip:{g.id}", f"One small thing could turn this around: whether it's "
                           f"true that {g.says}", "Gladwell", f"If it is, the answer becomes '{then}'. "
                           f"({ideas['The Tipping Point']})", g.rests_on)
    if "Power of Context" in ideas:
        looked_at = {r for g in s.groups for f in g.findings for r in (*f.rests_on, *f.answers)}
        for f in sorted(set(s.facts) - looked_at):
            if not s.facts[f].withdrawn and s.facts[f].kind != "guessed":
                yield Push("cautions", f"gladwell:context:{f}", f"Nobody looked at this part of it: {s.facts[f].says}",
                           "Gladwell", ideas["Power of Context"], (f,))


WORK = {"Taleb": taleb, "Gladwell": gladwell}
