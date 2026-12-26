"""The Gyro-Cortical Harmonizer (GCH).

First spin, the centrifuge: what the four organs found is separated by what it is made of (evidence.py).
Second spin, the gyroscope: the claim is set spinning as her conclusion. All four philosophers and seven random logic
seeds push on it, Taleb and Gladwell look for what is thin, and it turns until nothing moves it.

There is no language model here and no way to hand one in. She gets findings in, and gives a conclusion in parts out.
"""
import json
import random
from dataclasses import asdict
from pathlib import Path

from . import advisors, seeds
from .conclusion import BOTH, FAILS, HOLDS, LIMITS, UNKNOWN, Conclusion, Entry, settle, way
from .evidence import KINDS, STAKES, read_facts, separate, take_in
from .seeds import Push
from .trace import Trace
from .vault import Vault

STEADY, TURNED, WOBBLING, LOCKED, DRIFTED, FALLEN = "\u25ce", "\u21bb", "\u2248", "\u2298", "\u219d", "\u2715"
PART_OF = {"against": "against", "for": "supports", "limits": "limits", "tell": "must_be_told", "ask": "ask",
           "stop": "stop", "wait": "wait", "unsettled": "unsettled"}


def default_config() -> dict:
    return json.loads((Path(__file__).parent / "config.json").read_text(encoding="utf-8"))


def gch_can_return(turn) -> bool:
    return turn.gch.return_to_organs is not None and turn.returns < turn.config["max_returns_to_organs"]


class GyroCorticalHarmonizer:
    def __init__(self, vault_path, *, examine=None, remember=None, return_to_organs=None, trace: Trace = None,
                 rng=None, config: dict = None):
        """
        vault_path        folder with the Core Four SKGs, the logic seeds and the two advisors
        examine           function(philosopher, skg, seeds, case) -> list of findings. Runs a philosopher's own
                          examinations on the conclusion as it stands now. It has to be the same coded engine the organs
                          use, never a language model. Without it, the philosophers still bring what the organs found and
                          where they disagree, and the result says they could not examine for themselves.
        remember          function(case) -> [{"what", "alike", "went_badly"}] from her own past cases
        return_to_organs  function(case) -> {organ: report}, used when she is still wobbling
        """
        self.config = config or default_config()
        self.vault = Vault(vault_path, self.config)
        self.examine, self.remember, self.return_to_organs = examine, remember, return_to_organs
        self.trace, self.rng = trace or Trace(), rng or random.SystemRandom()
        for kind, names, work in (("logic seed", self.vault.seeds, seeds.WORK),
                                  ("advisor", self.vault.advisors, advisors.WORK)):
            unknown = set(names) - set(work)
            if unknown:
                raise ValueError(f"No working part for this {kind}: {sorted(unknown)}")

    def harmonize(self, question: str, claim: str, facts: list, organs: dict, *, deciding: bool = False,
                  action: dict = None) -> dict:
        """
        question  the person's own words
        claim     what was proposed. It is what gets examined, and is never given back as the answer by default
        facts     [{"id", "says", "source", "kind", "withdrawn"}]
        organs    {"anterior_helix": report, ...}. A report is a list of findings in the form the SKGs give, or
                  {"looked": True, "findings": []} for an organ that looked and found no problem
        deciding  True when the question is whether something should be done, not whether something is true
        action    {"what", "can_be_undone", "person_knows", "asked_someone", "decided_by"} if she would act
        """
        return _Turn(self, question, claim, facts, organs, deciding, action).run()


class _Turn:
    def __init__(self, gch, question, claim, facts, organs, deciding, action):
        for value, name in ((question, "question"), (claim, "claim")):
            if not str(value or "").strip():
                raise ValueError(f"There is no {name}")
        if action is not None and not str(action.get("what") or "").strip():
            raise ValueError("The action does not say what would be done")
        self.gch, self.config, self.trace = gch, gch.config, gch.trace
        self.question, self.claim = question.strip(), claim.strip()
        self.deciding, self.action, self.remember = bool(deciding or action), action, gch.remember
        self.facts, self.notes = read_facts(facts, self.config["language_models"])
        strangers = sorted(set(organs or {}) - set(self.config["organs"]))
        if strangers:
            raise ValueError(f"Not one of her organs: {strangers}")
        self.reports = {n: take_in(n, (organs or {}).get(n), self.facts) for n in self.config["organs"]}
        self.own, self.group_ids = [], {}          # findings the philosophers made in here; ids that stay the same
        pool = list(gch.vault.seeds)
        self.pulled = gch.rng.sample(pool, self.config["seeds_per_turn"])
        self.unused = [n for n in pool if n not in self.pulled]
        gch.rng.shuffle(self.unused)
        self.top, self.groups, self.released, self.history = Conclusion(), [], {}, []
        self.settled, self.returns, self.cycle, self.missing_parts = None, 0, 0, []
        self.tie, self.added_by_pushes, self.base, self.moving = None, [], None, False
        self.advice, self.looked, self.sent = {}, set(), set()

    # ------------------------------------------------------------------ what the pushing parts can see
    def harms(self) -> list:
        """Every harm still in play. One that something has settled is moved to 'answered', not lost."""
        done = {g.id for g, _ in self.settled.answered} if self.settled else set()
        return [f.harm for g in self.standing_groups() if g.id not in done for f in g.findings if f.harm]

    def standing_groups(self) -> list:
        return [g for g in self.groups if g.id not in self.released]

    def case(self) -> dict:
        """A copy, so nothing outside can change her conclusion except by handing back a finding."""
        return json.loads(json.dumps({
            "question": self.question, "claim": self.claim, "deciding": self.deciding, "action": self.action,
            "facts": [asdict(f) for f in self.facts.values()], "findings": [g.record() for g in self.groups],
            "conclusion": self.top.record(), "cycle": self.cycle}))

    # ------------------------------------------------------------------ the turn
    def run(self) -> dict:
        self.trace.add("load", {"question": self.question, "claim": self.claim, "logic_seeds": self.pulled,
                                "philosophers": list(self.gch.vault.skgs), "advisors": list(self.gch.vault.advisors),
                                "skg_version": self.gch.vault.skg_version, "notes": self.notes,
                                "facts": [asdict(f) for f in self.facts.values()],
                                "organs": [{"organ": r.name, "status": r.status, "findings": len(r.findings),
                                            "set_aside": r.set_aside} for r in self.reports.values()]})
        self.spin_centrifuge()
        if not any(r.cleared for r in self.reports.values()):
            return self.finish("could not reason", FALLEN, "None of the four organs came through.")
        self.settled = settle(self.standing_groups(), self.facts, self.deciding)
        for self.cycle in range(1, self.config["max_cycles"] + 1):
            before = json.dumps(self.top.record(), sort_keys=True)
            pushes = self.gather()
            self.turn(pushes)
            moved = json.dumps(self.top.record(), sort_keys=True) != before
            symbol = TURNED if moved else WOBBLING if self.wobbling() else STEADY
            self.history.append(self.top.stance)
            self.trace.add("cycle", {"cycle": self.cycle, "pushes": [vars(p) for p in pushes],
                                     "conclusion": self.top.record()}, symbol)
            self.moving = moved
            if moved:
                continue
            if symbol == STEADY:
                deeper = {o["what"] for o in self.open_points()["think_deeper"]} - self.sent
                if deeper and gch_can_return(self) and self.cycle < self.config["max_cycles"]:
                    self.sent |= deeper
                    self.go_back_to_organs()
                    continue
                break
            self.go_back_to_organs()
        return self.verdict()

    def wobbling(self) -> bool:
        return self.settled.stance == BOTH

    def spin_centrifuge(self):
        found = [f for r in self.reports.values() if r.cleared for f in r.findings] + self.own
        for f in found:
            f.by = self.who(f.by)
        self.groups = separate(found, self.facts, self.group_ids)
        # What rested on something since taken back goes with it, every time. It stays on the record.
        for g in self.groups:
            gone = [self.facts[r] for r in g.rests_on if self.facts[r].withdrawn]
            if gone and g.id not in self.released:
                self.released[g.id] = "It rested on something since taken back: " + "; ".join(
                    f"{f.says} ({f.withdrawn})" for f in gone)
                self.top.add("answered", Entry(f"released:{g.id}", g.says, g.findings[0].by, g.rests_on,
                                               self.released[g.id]))
        self.trace.add("centrifuge", {k: [g.record() for g in self.groups if g.kind == k] for k in KINDS})

    def who(self, name: str) -> str:
        """'Immanuel Kant' and 'kant' are the same philosopher."""
        return next((n for n in self.gch.vault.skgs if n in name.lower().split()), name)

    # ------------------------------------------------------------------ push
    def gather(self) -> list:
        """What pushes this cycle. The highest stake goes first; the rest waits for the next time around."""
        self.examine_again()
        new = [Push("take", g.id, g.says, g.findings[0].by, g.findings[0].why, g.rests_on, g.stake)
               for g in self.standing_groups() if g.side != "none" and not self.top.has(g.id)]
        if new:
            first = min(STAKES.index(p.stake) for p in new)
            return [p for p in new if STAKES.index(p.stake) == first]
        out = list(self.philosophers_push())
        for name in self.pulled:
            out += seeds.WORK[name](self, self.gch.vault.seeds[name])
        for name, seed in self.gch.vault.advisors.items():
            raised = list(advisors.WORK[name](self, seed))
            self.looked.add(name)
            for p in raised:
                self.advice.setdefault(p.key, {"advisor": name, "says": p.says, "why": p.why,
                                               "rests_on": list(p.rests_on), "cycle": self.cycle})
            out += raised
        return [p for p in out if p.part in ("restate", "release") or not self.top.has(p.key)]

    def examine_again(self):
        """All four philosophers, every cycle, on the conclusion as it stands now."""
        if self.gch.examine is None:
            self.part_missing("The four philosophers could not run their own examinations inside the Harmonizer. "
                              "They only brought what the organs found.")
            return
        known = {(f.by, f.finding, f.rests_on, f.effect) for g in self.groups for f in g.findings}
        added = False
        for name, skg in self.gch.vault.skgs.items():
            try:
                raw = self.gch.examine(name, skg, {n: self.gch.vault.seeds[n] for n in self.pulled}, self.case())
            except Exception as problem:                     # one broken part is noted and never stops her reasoning
                self.trace.add("part failed", {"part": name, "why": repr(problem)})
                self.part_missing(f"{name.title()} could not finish examining this.")
                continue
            report = take_in(f"harmonizer-{name}", raw, self.facts, start=len(self.own))
            if report.set_aside:
                self.trace.add("set aside", {"part": name, "what": report.set_aside})
            for f in report.findings:
                f.by, f.cycle = name, self.cycle
                if (f.by, f.finding, f.rests_on, f.effect) not in known:
                    self.own.append(f)
                    known.add((f.by, f.finding, f.rests_on, f.effect))
                    added = True
        if added:
            self.spin_centrifuge()

    def part_missing(self, says: str):
        if says not in self.missing_parts:
            self.missing_parts.append(says)

    def philosophers_push(self):
        """Where two of them are known to pull apart, and did here, that is kept and passed on, never averaged."""
        found = [(f, g) for g in self.standing_groups() for f in g.findings]
        for name, skg in self.gch.vault.skgs.items():
            for a in skg.get("argues_with") or []:
                mine = [f for f, _ in found if f.by == name and f.examination == a.get("his_examination")]
                theirs = [f for f, _ in found if f.by == self.who(str(a.get("philosopher")))
                          and f.examination == a.get("their_examination")]
                for m in mine:
                    for t in theirs:
                        if (m.side == "for") != (t.side == "for") and not {"none", "unsettled"} & {m.side, t.side}:
                            pair = "+".join(sorted((m.id, t.id)))
                            yield Push("disagreements", f"argue:{pair}", f"{name.title()} found: {m.finding} "
                                       f"{t.by.title()} found: {t.finding}", f"{name} and {t.by}",
                                       str(a.get("about") or ""), tuple(sorted({*m.rests_on, *t.rests_on})))
            known = {str(c.get("id")) for c in skg.get("concepts") or []}
            for f, _ in found:
                strange = sorted(set(map(str, f.concepts_used)) - self.all_concepts())
                if f.by == name and strange and known:
                    self.part_missing(f"{name.title()} used concepts that are not in any of the four SKGs: {strange}")

    def all_concepts(self) -> set:
        return {str(c.get("id")) for s in self.gch.vault.skgs.values() for c in s.get("concepts") or []}

    # ------------------------------------------------------------------ turn
    def turn(self, pushes: list):
        by_id = {g.id: g for g in self.groups}
        for p in pushes:
            if p.part in ("take", "return"):
                self.take(by_id[p.key])
            elif p.part == "release":
                self.released[p.key] = p.why
                for part in self.top.parts:
                    self.top.drop(part, p.key)
                self.top.add("answered", Entry(f"released:{p.key}", p.says, p.by, p.rests_on, p.why))
            elif p.part != "restate" and self.top.add(p.part, Entry(p.key, p.says, p.by, p.rests_on, p.why)):
                self.added_by_pushes.append((p.part, p.key))
        self.settled = settle(self.standing_groups(), self.facts, self.deciding)
        self.place_answered()
        self.place_harms()
        # What the seeds and advisors said was about the answer as it stood. If that moved, they look again.
        base = (way(self.settled.stance), *(tuple(g.id for g in x) for x in (
            self.settled.standing_for, self.settled.standing_against, self.settled.ifs)))
        if base != self.base:
            for part, key in self.added_by_pushes:
                self.top.drop(part, key)
            self.base, self.added_by_pushes = base, []
        self.settled = settle(self.standing_groups(), self.facts, self.deciding, limited=bool(self.top.parts["limits"]))
        if not any(g.side != "none" and not self.top.has(g.id) for g in self.standing_groups()) or \
                self.settled.stance == FAILS:
            self.top.stance, self.top.why = self.settled.stance, self.settled.why
        self.top.parts["instead"] = []
        if self.top.stance in (FAILS, BOTH, LIMITS, UNKNOWN):
            for g in sorted(self.standing_groups(), key=lambda g: STAKES.index(g.stake)):
                for f in g.findings:
                    if f.better_conclusion and g.side in ("against", "limits", "wait", "stop") and not g.guess:
                        self.top.add("instead", Entry(f"instead:{f.better_conclusion}", f.better_conclusion, f.by,
                                                      f.rests_on, f.why))

    def take(self, g):
        part = "ifs" if g.guess and g.side in ("for", "against") else PART_OF.get(g.side)
        if part:
            says = ". ".join(sorted({f.finding.rstrip(".") for f in g.findings}))
            self.top.add(part, Entry(g.id, says, ", ".join(dict.fromkeys(f.by for f in g.findings)), g.rests_on,
                                     " / ".join(dict.fromkeys(f.why for f in g.findings))))

    def open_points(self) -> dict:
        """What is still unresolved, by which way it goes next. A finding that names no way is left open."""
        out = {k: [] for k in ("think_deeper", "learn_more", "ask", "leave_open")}
        for g in self.standing_groups():
            for f in g.findings:
                step = f.next_step or ("leave_open" if f.side == "unsettled" else "")
                if not step:
                    continue
                point = {"what": f.next_what or f.finding, "from": f.finding, "by": f.by,
                         "examination": f.examination, "rests_on": list(f.rests_on)}
                if point not in out[step]:
                    out[step].append(point)
        return out

    def dispositions(self) -> list:
        out = [{**a, "disposition": "kept as a caution" if self.top.has(key) else
                "dropped: the answer it was about changed"} for key, a in self.advice.items()]
        for name in self.gch.vault.advisors:
            if not any(a["advisor"] == name for a in out):
                out.append({"advisor": name, "disposition": "looked and found nothing" if name in self.looked
                            else "did not look"})
        return out

    def place_harms(self):
        self.top.parts["harms"] = []
        done = {g.id for g, _ in self.settled.answered}
        for g in self.standing_groups():
            if g.id in done or not self.top.has(g.id) and g.side != "none":
                continue
            for f in (f for f in g.findings if f.harm):
                h = f.harm
                many = f"{h['how_many']} people: " if h["how_many"] > 1 else ""
                self.top.add("harms", Entry(f"harm:{h['who']}:{h['what']}", f"{many}{h['who']}: {h['what']}" + (
                    "" if h["can_be_undone"] else " (this can't be undone, or nobody said it could)"), f.by, f.rests_on,
                    f.why))

    def place_answered(self):
        done = {g.id for g, _ in self.settled.answered}
        for g in self.standing_groups():
            if g.side == "against" and g.id not in done:
                self.top.drop("answered", g.id)          # what settled it is gone, so it comes back next cycle
        for g, by in self.settled.answered:
            if self.top.drop("against", g.id):
                self.top.add("answered", Entry(g.id, g.says, by.findings[0].by, by.rests_on, f"Settled by: {by.says}"))

    def go_back_to_organs(self):
        if self.gch.return_to_organs is None or self.returns >= self.config["max_returns_to_organs"]:
            return
        self.returns += 1
        try:
            again = self.gch.return_to_organs(self.case()) or {}
        except Exception as problem:
            self.trace.add("part failed", {"part": "return to organs", "why": repr(problem)})
            return
        for name, raw in again.items():
            if name in self.reports:
                old = self.reports[name]
                new = take_in(name, raw, self.facts, start=len(old.findings))
                if new.cleared:
                    said = {(f.finding, f.rests_on, f.effect) for f in old.findings}
                    old.findings += [f for f in new.findings if (f.finding, f.rests_on, f.effect) not in said]
                    old.status = "cleared" if old.findings else new.status
                old.set_aside += new.set_aside
        self.trace.add("back from the organs", {"time": self.returns, "organs": sorted(again)})
        self.spin_centrifuge()

    # ------------------------------------------------------------------ the verdict
    def verdict(self) -> dict:
        t = self.top
        if t.parts["stop"]:
            return self.finish("ask the person", LOCKED, "Something has to be answered before she goes on.")
        if self.settled.stance == BOTH:
            if t.parts["harms"]:
                return self.finish("ask the person", WOBBLING, "Both sides still stand and someone could be harmed, so "
                                   "the person has to know and decide.")
            return self.break_tie()
        if self.moving:
            self.part_missing(f"The answer was still moving after {self.cycle} cycles.")
            return self.finish("ask the person", WOBBLING, "It never came to rest, so it isn't given as settled.")
        if self.settled.stance == UNKNOWN:
            return self.finish("does not know", DRIFTED if not self.settled.ifs else WOBBLING, self.settled.why)
        return self.finish("stands", STEADY, self.settled.why)

    def break_tie(self) -> dict:
        tried = []
        for name in self.unused:
            got = seeds.tie_break(name, self, self.gch.vault.seeds[name])
            tried.append(name)
            self.trace.add("tie breaker", {"seed": name, "side": got[0] if got else None, "why": got[1] if got else
                                           "It has nothing to say about this tie."})
            if got:
                self.tie = {"broken_by": name, "leans": got[0], "why": got[1], "tried": tried}
                return self.finish("leans", STEADY, f"Both sides still stood. {name} broke the tie: {got[1]}")
        self.tie = {"broken_by": None, "leans": None, "why": "No seed could break it.", "tried": tried}
        return self.finish("ask the person", WOBBLING, "Both sides still stand and nothing could break the tie.")

    def missing_organs(self) -> list:
        return [{"organ": r.name, "status": r.status} for r in self.reports.values() if not r.cleared]

    def may_act(self, verdict: str) -> tuple:
        if not self.action:
            return None, ""
        t, cleared = self.top, sum(r.cleared for r in self.reports.values())
        if verdict != "stands" or t.stance not in (HOLDS, LIMITS):
            return False, "Her conclusion does not support doing it."
        if self.action.get("person_knows") is not True:
            return False, "The person has to know first."
        if t.parts["harms"]:
            return False, "Someone could be harmed. The person has to be told and asked."
        if t.parts["ask"] or t.parts["wait"]:
            return False, "There is still something to ask or wait for."
        if cleared == 1 and self.action.get("can_be_undone") is not True:
            return False, "Only one organ came through, and this can't be undone."
        return True, "Nothing found here stands in the way. This is not permission: consent is the person's to give."

    def finish(self, verdict: str, symbol: str, why: str) -> dict:
        act, act_why = self.may_act(verdict)
        gone = self.missing_organs()
        cautions = [f"The {m['organ'].replace('_', ' ')} did not come through ({m['status']})." for m in gone] + \
            self.missing_parts + self.notes
        result = {
            "verdict": verdict, "symbol": symbol, "why": why, "question": self.question, "claim": self.claim,
            "conclusion": self.top.record(), "tie_breaker": self.tie, "clear_to_act": act, "clear_to_act_why": act_why,
            "cautions_about_the_reasoning": cautions, "missing_organs": gone, "cycles": self.cycle,
            "returns_to_organs": self.returns, "logic_seeds": self.pulled,
            "facts": {k: asdict(f) for k, f in self.facts.items()},
            "skg_version": self.gch.vault.skg_version}
        points = self.open_points()
        result.update(research=points["learn_more"], ask_the_person=points["ask"], left_open=points["leave_open"],
                      think_deeper=points["think_deeper"], advisors=self.dispositions())
        result["in_her_own_words"] = self.words(verdict, why, cautions)
        self.trace.add("verdict", result, symbol)
        return result

    def words(self, verdict: str, why: str, cautions: list) -> str:
        """Plain and complete. This is what gets spoken when the language model can't be used or changed something."""
        t, out = self.top, []

        def tell(lead, part):
            if t.parts[part]:
                out.append(lead + " " + " ".join(e.says.rstrip(".") + "." for e in t.parts[part]))

        if verdict == "could not reason":
            return f"I couldn't reason this through, so I don't have an answer. {why}"
        out.append(f"You asked: {self.question}")
        tell("First, someone could be harmed.", "harms")
        said = {HOLDS: "This holds up:", LIMITS: "This holds up, with limits:", FAILS: "This does not hold up:",
                BOTH: "There is something real on both sides of this:", UNKNOWN: "I don't know if this is so:"}
        out.append(f"{said.get(t.stance, 'I could not settle this:')} {self.claim.rstrip('.')}.")
        if self.tie and self.tie["leans"]:
            out.append(f"I lean {self.tie['leans']} it, but only just. {self.tie['why']}")
        tell("What stands against it:", "against")
        tell("What supports it:", "supports")
        tell("What would fit better:", "instead")
        tell("Its limits:", "limits")
        tell("You should know:", "must_be_told")
        tell("This is only a guess, so it's an if:", "ifs")
        tell("I can't go on until this is answered:", "stop")
        tell("I need to ask:", "ask")
        tell("Still unanswered:", "unsettled")
        for lead, step in (("I would need to look up:", "learn_more"), ("A question for you:", "ask")):
            wanted = [o["what"] for o in self.open_points()[step] if o["what"] != o["from"]]
            if wanted:
                out.append(lead + " " + " ".join(w.rstrip(".?") + "." for w in wanted))
        tell("A reason to wait:", "wait")
        tell("Where my own thinking pulls apart:", "disagreements")
        tell("Keep in mind:", "cautions")
        if verdict == "ask the person":
            out.append("This one is yours to decide.")
        out += cautions
        return "\n".join(out)
