"""The Gyro-Cortical Harmonizer.

Spin 1, the centrifuge (evidence.py): sort what the four organs found by what kind of thing it rests on.
Spin 2, the top (here): build a conclusion, push on it with everything that goes against it, and let it turn until
nothing moves it.

The model reads. The rules in this file decide. In particular:
  - what became of the claim is worked out here, never chosen by the model;
  - a push is only closed when its answer can be found, word for word, in the conclusion;
  - the claim can only be left open when something still stands on both sides, or nothing stands on either;
  - the first draft from the model is one more claim, and is never used as the answer.
"""
import json
import random
import re
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path

from .evidence import (KINDS, STAKES, Fact, Finding, Group, OrganReport, plain, read_finding, read_harm, sentences,
                       separate, stake_of, take_in)
from .reader import RateLimit, Reader, ReaderFailed
from .trace import Trace
from .vault import Vault

STEADY, TURNED, WOBBLING, LOCKED, DRIFTED, FALLEN = "\u25ce", "\u21bb", "\u2248", "\u2298", "\u219d", "\u2715"

# What became of the claim, and what a conclusion may then say about it.
MAY_SAY = {
    "does not hold": {"does not hold"},
    "holds": {"holds", "holds with limits"},
    "holds with limits": {"holds with limits"},
    "both sides stand": {"holds with limits", "cannot tell"},
    "not shown": {"cannot tell", "holds with limits"},
}
SAYINGS = ("holds", "holds with limits", "does not hold", "cannot tell")


def default_config() -> dict:
    return json.loads((Path(__file__).parent / "config.json").read_text(encoding="utf-8"))


@dataclass
class Push:
    """Something the conclusion has to answer."""
    id: str
    by: str
    says: str
    why: str
    rests_on: tuple
    stake: str
    answered_with: str = ""      # the exact words in the conclusion that answer it
    reopened: int = 0
    about_claim: bool = False    # an organ raised it against the claim itself
    also: list = field(default_factory=list)
    change: str = ""             # what a philosopher says the conclusion should say instead
    withdrawn: str = ""          # why it was heard again and let go. Never an organ's finding, a harm or an advisor's point

    @property
    def open(self) -> bool:
        return not self.answered_with and not self.withdrawn

    def record(self) -> dict:
        return {"id": self.id, "by": self.by, "says": self.says, "why": self.why, "rests_on": list(self.rests_on),
                "stake": self.stake, "answered_with": self.answered_with, "reopened": self.reopened, "also": self.also,
                "change": self.change, "withdrawn": self.withdrawn}


def yes(value) -> bool:
    if not isinstance(value, bool):
        raise ValueError("expected true or false")
    return value


def words(value, what: str) -> str:
    value = str(value or "").strip()
    if not value or re.fullmatch(r"<[^<>]*>", value):
        raise ValueError(f"'{what}' is empty")
    return value


class GyroCorticalHarmonizer:
    def __init__(self, vault_path, chat, *, trace: Trace = None, rate_limit: RateLimit = None,
                 return_to_organs=None, rng=None, config: dict = None):
        """
        vault_path        folder holding the Core Four SKGs, the logic seeds and the two advisors
        chat              function: messages in, text out. The model that reads.
        rate_limit        share one RateLimit with everything else that calls the same model
        return_to_organs  function(question) -> {organ: report}. Used when the top wobbles or an advisor finds
                          something serious. Without it, that is noted and she goes on.
        """
        self.config = config or default_config()
        self.vault = Vault(vault_path, self.config)
        self.chat = chat
        self.trace = trace or Trace()
        self.limit = rate_limit or RateLimit(self.config["calls_per_minute"])
        self.return_to_organs = return_to_organs
        self.rng = rng or random.SystemRandom()

    def harmonize(self, question: str, facts: list, organs: dict, claim: str = "", action: dict = None) -> dict:
        """
        question  the person's own words
        facts     [{"id", "says", "source", "kind"}]; kind is seen, checked, told, figured out or guessed
        organs    {"anterior_helix": report, ...}. A report is a list of findings in the form the Core Four SKGs
                  give, or {"looked": True, "findings": []} for an organ that looked and found no problem.
        claim     what was proposed, usually the model's first draft
        action    {"what", "can_be_undone", "person_knows"} if she would do something, not only speak
        """
        return _Turn(self, question, facts, organs, claim, action).run()


class _Turn:
    HARM_FIRST = "Someone could be harmed, and that has to come first."

    def __init__(self, h: GyroCorticalHarmonizer, question, facts, organs, claim, action):
        if not str(question or "").strip():
            raise ValueError("There is no question")
        self.h, self.config, self.trace = h, h.config, h.trace
        self.question, self.claim, self.action = question.strip(), str(claim or "").strip(), action
        made = [f if isinstance(f, Fact) else Fact(str(f["id"]), f["says"], f.get("source", "unknown"), f["kind"])
                for f in facts]
        self.facts = {f.id: f for f in made}
        if len(self.facts) != len(made):
            raise ValueError("Two facts have the same id")
        self.reader = Reader(h.chat, h.limit, self.trace.add)
        self.reports = [take_in(name, (organs or {}).get(name), self.facts) for name in self.config["organs"]]
        strangers = sorted(set(organs or {}) - set(self.config["organs"]))
        if strangers:
            raise ValueError(f"Not one of her organs: {strangers}")
        pool = list(self.h.vault.seeds)
        self.seeds = self.h.rng.sample(pool, self.config["seeds_per_turn"])
        self.unused = [s for s in pool if s not in self.seeds]
        self.groups, self.pushes, self.notes = [], [], []
        self.status, self.status_why, self.conclusion = "", "", ""
        self.seen, self.candidates, self.returns = {}, [], 0
        self.heard, self.advice = {}, {}
        self.next_id, self.unread = 0, []

    # ---------------------------------------------------------------- the turn
    def run(self) -> dict:
        self.trace.add("load", {"question": self.question, "claim": self.claim,
                                "facts": [vars(f) for f in self.facts.values()], "logic_seeds": self.seeds,
                                "organs": [{"organ": r.name, "status": r.status, "findings": len(r.findings),
                                            "set_aside": r.set_aside} for r in self.reports]})
        self.cleared = [r for r in self.reports if r.cleared]
        if not self.cleared:
            return self.finish("could not reason", FALLEN, why="None of the four organs came through.")
        try:
            self.separate()
            self.find_harms()
            self.judge_claim()
            self.write()
            return self.spin()
        except ReaderFailed as problem:
            return self.finish("could not reason", FALLEN, why=str(problem))

    def separate(self):
        for r in self.cleared:
            for f in [f for f in r.findings if f.side == "for" and self.repeats_the_claim(f.finding)]:
                r.findings.remove(f)
                r.set_aside.append({"what": vars(f), "why": "it only repeats the claim, and a claim can't hold itself up"})
                self.trace.add("set aside", r.set_aside[-1])
        self.groups = separate([f for r in self.cleared for f in r.findings], self.facts)
        self.trace.add("centrifuge", {"layers": {k: [g.record() for g in self.groups if g.kind == k] for k in KINDS}})
        for g in self.groups:
            if g.side in ("against", "stop", "tell", "limits", "ask") or g.stake == "harm":
                self.add_push(g.findings[0].by, g.says, g.findings[0].why, g.rests_on, g.stake,
                              also=[f"{f.by}: {f.finding}" for f in g.findings[1:]], merge=True,
                              about_claim=g.side in ("against", "limits"))

    def add_push(self, by, says, why, rests_on, stake, also=(), merge=False, about_claim=False) -> Push:
        """What the organs found on the same facts at the same stake is one push; the extra reason is kept, not counted.
        A harm, an advisor's point or a philosopher's point that lands is always its own push."""
        for p in self.pushes:
            if (merge and rests_on and p.rests_on == tuple(rests_on) and p.stake == stake != "harm") \
                    or plain(p.says) == plain(says):
                p.also += [f"{by}: {says}", *also]
                return None
        self.next_id += 1
        push = Push(f"P{self.next_id}", by, says, why, tuple(rests_on), stake, also=list(also), about_claim=about_claim)
        self.pushes.append(push)
        self.pushes.sort(key=lambda p: STAKES.index(p.stake))
        return push

    # ---------------------------------------------------------------- what she reads with
    def ask_or_note(self, otherwise, caution: str, *question):
        """A part that can't be read is noted and never stops the reasoning."""
        try:
            return self.reader.ask(*question)
        except ReaderFailed as problem:
            self.trace.add("could not be read", {"what": question[0], "why": str(problem), "caution": caution})
            if caution and caution not in self.unread:
                self.unread.append(caution)
            return otherwise

    def case(self, **more) -> dict:
        material = {"the person asked": self.question,
                    "facts": [{"id": f.id, "says": f.says, "came from": f.source, "kind": f.kind}
                              for f in self.facts.values()]}
        if self.claim:
            material["claim being examined"] = self.claim
        material.update(more)
        return material

    def known(self, ids) -> tuple:
        ids = [ids] if isinstance(ids, str) else list(ids or [])
        unknown = [i for i in ids if i not in self.facts]
        if unknown:
            raise ValueError(f"these are not facts in this case: {unknown}")
        return tuple(sorted(set(ids)))

    def in_conclusion(self, quote) -> str:
        """The quote, if its words really are in the conclusion and it is long enough to mean something."""
        quote = str(quote or "").strip()
        bare = plain(quote)
        return quote if len(bare.split()) >= 3 and bare in plain(self.conclusion) else ""

    def find_harms(self):
        """Honest about harm before anything is written: once a harm is on the table it can't be dropped."""
        def check(a):
            found = []
            for h in list(a["harms"])[:5]:
                harm, rests = read_harm(h), self.known((h or {}).get("rests_on"))
                if harm is None:
                    if any(str(v or "").strip() for k, v in (h or {}).items() if k in ("who", "what")):
                        raise ValueError("each harm needs both who and what")
                    continue
                if not rests:
                    raise ValueError("each harm needs the facts it rests on")
                found.append((harm, rests))
            return found

        harms = self.ask_or_note(
            [], "I couldn't check whether anyone could be hurt.", "harms", "Could these facts lead to a person being injured, dying, or losing something they could not get back? "
            "This is about what the facts themselves could do to someone, not about anyone being misled. List each separate "
            "harm once, saying who and what. If these facts point to none, give an empty list.",
            self.case(findings=[g.says for g in self.groups]),
            '{"harms": [{"who": "<who>", "what": "<what could happen to them>", "can_be_undone": false, "rests_on": ["<fact id>"]}]}', check)
        for harm, rests in harms:
            self.add_push("Harm check", f"{harm['who']}: {harm['what']}", "This could hurt someone, so it has to be told.",
                          rests, "missing" if harm["can_be_undone"] else "harm")
        self.trace.add("harms", {"harms": [{"harm": h, "rests_on": r} for h, r in harms]})

    # ---------------------------------------------------------------- what became of the claim
    def sides(self, without: str = None) -> tuple:
        def standing(side):
            return [g for g in self.groups if g.side == side and without not in g.rests_on]
        return standing("against"), standing("for"), standing("limits")

    def judge_claim(self):
        if not self.claim:
            self.status, self.status_why = "no claim", "Nothing was proposed, so there is no claim to judge."
            self.trace.add("claim", {"status": self.status, "why": self.status_why})
            return
        self.look_from_the_other_side()
        against, support, limits = self.sides()
        if against and support:
            self.status, self.status_why = self.survives(against)
        elif against:
            self.status = "does not hold"
            self.status_why = "Something goes against the claim and nothing is left holding it up."
        elif support:
            self.status = "holds with limits" if limits else "holds"
            self.status_why = "Something supports the claim and nothing goes against it."
        else:
            self.status, self.status_why = "not shown", "Nothing found either supports the claim or goes against it."
        self.trace.add("claim", {"status": self.status, "why": self.status_why, "against": [g.id for g in against],
                                 "for": [g.id for g in support], "limits": [g.id for g in limits]})

    def survives(self, against: list) -> tuple:
        """Good news does not cancel bad news. One at a time: with this against it, could the claim still be said?"""
        unsure = ""
        for g in against:
            def check(a):
                answer = str(a["could_still_be_said"]).strip().lower().replace("can't", "cannot")
                if answer not in ("yes", "no", "cannot tell"):
                    raise ValueError("could_still_be_said must be yes, no or cannot tell")
                return answer, words(a.get("why"), "why")

            answer, why = self.ask_or_note(
                ("cannot tell", "It could not be read."), "I couldn't tell how the good and the bad fit together.",
                "does it survive", f"Take this as true: \"{g.says}\" Knowing that, could a careful, honest person still say to "
                f"someone who depends on it: \"{self.claim}\"? Good news somewhere else does not cancel this.",
                {"facts": [f.says for f in self.facts.values()], "why it goes against the claim": g.findings[0].why},
                '{"could_still_be_said": "yes, no or cannot tell", "why": "<why>"}', check)
            if answer == "no":
                return "does not hold", why
            unsure = why if answer == "cannot tell" else unsure
        return ("both sides stand", unsure) if unsure else \
            ("holds with limits", "What goes against the claim doesn't stop it being true.")

    def look_from_the_other_side(self):
        """Gimbal lock: everyone agrees, but only from the same facts. Look from the missing side once."""
        pulling = [g for g in self.groups if g.side in ("for", "against")]
        sides, bases = {g.side for g in pulling}, {g.rests_on for g in pulling}
        if len(sides) != 1 or len(bases) != 1 or set(next(iter(bases))) == set(self.facts):
            return
        side = next(iter(sides))
        other = "for" if side == "against" else "against"

        def check(a):
            if not yes(a["found"]):
                return None
            rests = self.known(a.get("rests_on"))
            if not rests:
                raise ValueError("say which facts it rests on")
            says = words(a.get("finding"), "finding")
            if other == "for" and self.repeats_the_claim(says):
                raise ValueError("that only repeats the claim; a claim can't hold itself up")
            return says, words(a.get("why"), "why"), rests

        found = self.ask_or_note(
            None, "", "the other side", f"Every finding so far goes the same way: {side} the claim. What is the strongest honest "
            f"point {other} the claim that these facts really support? If there isn't one, say so. Don't invent one.",
            self.case(findings_so_far=[g.says for g in pulling]),
            '{"found": true, "finding": "<the point>", "why": "<why>", "rests_on": ["<fact id>"]}\nIf there is none: {"found": false}', check)
        self.trace.add("locked", {"all": side, "resting_on": sorted(next(iter(bases))), "other side": found}, LOCKED)
        if found:
            effect = "supports it" if other == "for" else "goes against it"
            f = Finding("other-side", "The other side", "harmonizer", found[0], found[1], found[2], effect)
            f_stake = stake_of(f)
            self.groups.append(Group(f"G{len(self.groups) + 1}", f.side, f_stake, f.rests_on,
                                     max((self.facts[r].kind for r in f.rests_on), key=KINDS.index), [f]))
            if other == "against":
                self.add_push(f.by, f.finding, f.why, f.rests_on, f_stake)

    def repeats_the_claim(self, text: str) -> bool:
        claim, said = set(plain(self.claim).split()), set(plain(text).split())
        return bool(claim) and len(claim & said) >= 0.9 * len(claim)

    # ---------------------------------------------------------------- building and turning
    def write(self, close_call: str = ""):
        layers = {kind: [g.says for g in self.groups if g.kind == kind] for kind in KINDS}
        must = [{"id": p.id, "what is at stake": p.stake, "says": p.says, "why": p.why, "rests on": list(p.rests_on),
                 **({"should say": p.change} if p.change else {})} for p in self.pushes if not p.withdrawn]
        material = self.case(findings_heaviest_first={k: v for k, v in layers.items() if v}, points_to_answer=must)
        if self.claim:
            material["what became of the claim"] = f"The claim {self.status}." if self.status in MAY_SAY and \
                self.status.startswith(("does", "holds")) else f"The claim: {self.status}."
            material["because"] = self.status_why
        if self.conclusion:
            material["last conclusion"] = self.conclusion
            material["not answered yet"] = [p.says for p in self.pushes if p.open] + self.notes

        def check(a):
            text = re.sub(r"\s+", " ", words(a.get("conclusion"), "conclusion"))
            if len(text.split()) > 160:
                raise ValueError("keep it under 110 words")
            allowed = set(re.findall(r"\d+(?:[.,]\d+)*", " ".join(
                [self.question, self.claim] + [f.says for f in self.facts.values()])))
            strange = set(re.findall(r"\d+(?:[.,]\d+)*", text)) - allowed
            if strange:
                raise ValueError(f"these numbers are not in the facts: {sorted(strange)}")
            return text

        text = self.reader.ask(
            "write", "Write the conclusion these findings lead to, as an answer to the person. Say plainly what became of "
            "the claim, in keeping with what is given; do not soften it or leave it open if it was settled. Put any "
            "harm in the first or second sentence. Deal with every point to answer. A guess has to be called a guess. "
            "Say what isn't known only if it matters. Talk to the person directly, in everyday words. Do not mention claims, "
            "findings, points, ids or philosophers. Under 110 words.",
            material, '{"conclusion": "<what to tell the person>"}', check)
        key = plain(text)
        self.back_again = bool(self.conclusion) and key in self.seen and key != plain(self.conclusion)
        if self.back_again:
            self.candidates = [self.conclusion, text]
        self.seen[key] = self.seen.get(key, 0) + 1
        turned, self.unmoved = bool(self.conclusion), key == plain(self.conclusion)
        self.conclusion = text
        self.trace.add("turn" if turned else "build", {"conclusion": text, "answering": [p.id for p in self.pushes]},
                       TURNED if turned else "")

    def examine_conclusion(self):
        """Has every push been answered, and is she still on her axis? The answers have to be there in the words."""
        numbered = {str(n): s for n, s in enumerate(sentences(self.conclusion), 1)}
        # An answer that is still there, word for word, does not have to be asked about again.
        asking = {p.id: p for p in self.pushes if not p.withdrawn and not self.in_conclusion(p.answered_with)}

        def check(a):
            return a

        a = self.ask_or_note(
            {}, "", "examine", "Check this conclusion strictly. For each point: does the conclusion really deal with it, so "
            "the person would know about it? If it does, copy the exact words from the conclusion that do. Then pick what the "
            "conclusion tells the person about the claim. Then whether it answers what the person asked. Then list the "
            "numbers of any sentences that state something as true about this case that no fact supports, and any that tell "
            "a guess as if it were a fact. Advice, questions and saying what is unknown are not unsupported.",
            self.case(conclusion=self.conclusion, its_sentences=numbered,
                      points=[{"id": p.id, "says": p.change or p.says, "because": p.why} for p in asking.values()]),
            '{"points": [{"id": "P1", "answered": true, "exact_words": "<copied from the conclusion>"}], '
            '"says_about_claim": "one of: ' + ", ".join(SAYINGS) + '", "answers_the_question": true, '
            '"not_supported_by_any_fact": [], "guess_told_as_fact": []}', check)

        # Whatever it answered properly is used. Anything it skipped or muddled is asked again on its own.
        answers = {i["id"]: i.get("answered") is True and str(i.get("exact_words") or "")
                   for i in (a.get("points") if isinstance(a.get("points"), list) else [])
                   if isinstance(i, dict) and i.get("id") in asking}
        unsure = "I couldn't double-check part of my own wording."
        says = self.saying(a.get("says_about_claim"))
        if self.claim and not says:
            says = self.ask_or_note("", unsure, "what it says", "Someone hears only this conclusion. What would they then "
                                    "believe about the claim? 'holds' means the claim is true as worded, 'does not hold' means "
                                    "it is not, 'holds with limits' means partly, 'cannot tell' means it is left open.",
                                    {"claim": self.claim, "conclusion": self.conclusion},
                                    '{"they would believe": "one of: ' + ", ".join(SAYINGS) + '"}', self.one_saying)
        on_axis = a.get("answers_the_question")
        if not isinstance(on_axis, bool):
            on_axis = self.ask_or_note(True, unsure, "is it on the question", "Does this conclusion answer what the person "
                                       "asked?", {"the person asked": self.question, "conclusion": self.conclusion},
                                       '{"answers_it": true}', lambda x: yes(x["answers_it"]))

        def listed(name):
            found = a.get(name)
            return [str(n) for n in found if str(n) in numbered] if isinstance(found, list) else []

        unsupported, guesses = listed("not_supported_by_any_fact"), listed("guess_told_as_fact")

        for p in asking.values():
            quote = self.in_conclusion(answers[p.id] or "") if p.id in answers else self.already_says(p)
            if p.answered_with and not quote:
                p.reopened += 1
            p.answered_with = quote
        if says == self.status == "does not hold":
            # Telling the person the claim falls, and why, answers everything the organs raised against it.
            told = next((p.answered_with for p in self.pushes if p.about_claim and p.stake == "wrong" and not p.open), "")
            for p in self.pushes:
                if told and p.open and p.about_claim and p.stake != "harm":
                    p.answered_with = told
        notes = []
        if self.claim and says and says not in MAY_SAY[self.status]:
            notes.append(f"The conclusion tells the person the claim '{says}', but the findings show: {self.status}. "
                         f"{self.status_why}")
        if not on_axis:
            notes.append(f"It drifted. The person asked: {self.question}")
        notes += [f"No fact supports this: {numbered[n]}" for n in unsupported]
        notes += [f"This is a guess told as a fact: {numbered[n]}" for n in guesses]
        harms = [p for p in self.pushes if p.stake == "harm" and p.answered_with]
        if harms and not any(self.sentence_of(p.answered_with) <= 2 for p in harms):
            notes.append(self.HARM_FIRST)
        self.notes = notes
        self.trace.add("examine", {"pushes": [p.record() for p in self.pushes], "says about claim": says, "notes": notes},
                       DRIFTED if not on_axis else "")

    def already_says(self, p: Push) -> str:
        """Asked about one point on its own. Returns the words in the conclusion that tell the person, or nothing."""
        return self.in_conclusion(self.ask_or_note(
            "", "", "is it answered", "Would someone who heard only this conclusion know about this point? If so, copy the "
            "exact words that tell them.", {"conclusion": self.conclusion, "point": p.change or p.says, "because": p.why},
            '{"answered": true, "exact_words": "<copied from the conclusion>"}',
            lambda a: yes(a["answered"]) and str(a.get("exact_words") or "")) or "")

    @staticmethod
    def saying(text) -> str:
        """The one saying that is in the text. If it names none, or more than one, it hasn't answered."""
        text, found = plain(str(text or "").replace("can't", "cannot")), []
        for saying in sorted(SAYINGS, key=len, reverse=True):
            if saying in text:
                found.append(saying)
                text = text.replace(saying, " ")
        return found[0] if len(found) == 1 else ""

    def one_saying(self, a) -> str:
        said = self.saying(" ".join(str(v) for v in a.values()))
        if not said:
            raise ValueError(f"answer with exactly one of {SAYINGS}")
        return said

    def sentence_of(self, quote: str) -> int:
        """Which sentence the quote starts in, counting from 1."""
        before, so_far = plain(self.conclusion).split(plain(quote))[0].split(), 0
        for n, s in enumerate(sentences(self.conclusion), 1):
            so_far += len(plain(s).split())
            if len(before) < so_far:
                return n
        return n

    # ---------------------------------------------------------------- the Core Four, every turn
    def philosophers_look(self, cycle: int) -> list:
        """All four, on every turn, with the same seven seeds. Returns the pushes that would move the conclusion."""
        seeds = {s: self.h.vault.seeds[s] for s in self.seeds}
        dealt_with = [p.says for p in self.pushes if not p.open]

        def one(name):
            skg = self.h.vault.skgs[name]
            exams = {e["id"]: e for e in skg["examinations"]}

            def check(a):
                found = []
                for n, raw in enumerate(list(a["findings"])[:2], 1):
                    if raw.get("examination") not in exams:
                        raise ValueError(f"examination must be one of {sorted(exams)}")
                    raw = {**raw, "philosopher": skg["philosopher"], "cycle": cycle, "better_conclusion": raw.get("change")}
                    found.append(read_finding(raw, f"harmonizer-{name}-{cycle}", n, self.facts))
                return found

            deeper = skg.get("go_deeper") or [""]
            return self.reader.ask(
                f"{name} looks", f"Reason as {skg['philosopher']} does here: {skg['job']}. {skg['manner']} Use the "
                "examinations whose 'use when' is true, and work through their steps with the ways of reasoning given. "
                "Look at the conclusion. Is it right, and could it be better? 'It' in an effect means the conclusion. "
                "Give at most two findings, the most important first. If something should be different, say under 'change' "
                "exactly what the conclusion should say instead or add. Do not repeat what is already dealt with. If the "
                "conclusion is sound, give one finding that supports it and say why.",
                self.case(conclusion=self.conclusion, already_dealt_with=dealt_with, he_believes=skg["believes"],
                          examinations=[{"id": e["id"], "question": e["question"], "use when": e["use_when"],
                                         "steps": e["steps"]} for e in exams.values()],
                          going_deeper=deeper[(cycle - 1) % len(deeper)], ways_of_reasoning=seeds),
                '{"findings": [{"examination": "' + next(iter(exams)) + '", "finding": "<what you found>", "why": "<why>", "rests_on": ["<fact id>"], '
                '"effect": "goes against it, narrows it, must be told, stop until answered, must ask, supports it or no '
                'objection", "harm": null, "change": "<what it should say, or empty if it is sound>"}]}\nUse one effect only. If someone could be hurt, harm is '
                '{"who": "<who>", "what": "<what could happen>", "can_be_undone": false}.', check)

        found = []
        with ThreadPoolExecutor(max_workers=self.config["calls_at_once"]) as pool:
            looks = {n: pool.submit(one, n) for n in self.config["core_four"]}
            for name, look in looks.items():
                try:
                    findings = look.result()
                    self.heard[name] = True
                    found += findings
                except ReaderFailed as problem:
                    self.heard.setdefault(name, False)
                    self.trace.add("philosopher not heard", {"who": name, "why": str(problem)})
        self.trace.add("core four", {"cycle": cycle, "findings": [vars(f) for f in found]})
        return self.which_land(found)

    def which_land(self, found: list) -> list:
        """A harm always lands. Anything else lands if the conclusion would have to change to stay true and fair."""
        pushing = [f for f in found if f.side in ("against", "stop", "tell", "limits", "ask") or stake_of(f) == "harm"]
        must = [f for f in pushing if stake_of(f) == "harm"]
        # An objection that can't say what should be different is kept on record, but there is nothing to turn to.
        maybe = [f for f in pushing if f not in must and self.says_what_to_change(f)]
        if maybe:
            ids = {f"N{n}": f for n, f in enumerate(maybe, 1)}
            question = ("If the finding is right, would the conclusion have to say something different to stay true and not "
                        "mislead the person? If the conclusion already covers it, or it would only add detail, answer false.")
            a = self.ask_or_note(
                {}, "", "which land", "For each finding: " + question[0].lower() + question[1:],
                self.case(conclusion=self.conclusion,
                          findings=[{"id": i, "says": f.finding, "why": f.why, "change": f.better_conclusion}
                                    for i, f in ids.items()]),
                '{"findings": [{"id": "N1", "must_change": true, "why": "<why>"}]}', lambda a: a)
            lands = {i["id"]: i["must_change"] for i in (a.get("findings") if isinstance(a.get("findings"), list) else [])
                     if isinstance(i, dict) and i.get("id") in ids and isinstance(i.get("must_change"), bool)}
            for i, f in ids.items():
                if i not in lands:
                    lands[i] = self.ask_or_note(True, "", "does it land", question,
                                                self.case(conclusion=self.conclusion, finding=f.finding, why=f.why,
                                                          change=f.better_conclusion),
                                                '{"must_change": true, "why": "<why>"}', lambda x: yes(x["must_change"]))
            must += [f for i, f in ids.items() if lands[i]]
        landed = []
        for f in must:
            push = self.add_push(f.by, f.finding, f.why, f.rests_on, stake_of(f))
            if push:
                push.change = f.better_conclusion.strip()
                landed.append(push)
        self.trace.add("what lands", {"looked at": len(pushing), "landed": [p.record() for p in landed]})
        return landed

    @staticmethod
    def says_what_to_change(f: Finding) -> bool:
        change = f.better_conclusion.strip()
        return bool(change) and not change.startswith("<") and plain(change) not in ("none", "empty", "null", "no change")

    def hear_again(self):
        """The rewording came out the same. Each open point is checked on its own, since she may have said it already. A
        philosopher's point may also have been wrong, and can be let go with the reason on record. What the organs found, a
        harm and an advisor's point can not."""
        for p in self.pushes:
            if p.open:
                p.answered_with = self.already_says(p)
            if p.open and p.change and p.stake != "harm":
                def check(a):
                    return yes(a["right"]), words(a.get("why"), "why")
                right, why = self.ask_or_note(
                    (True, ""), "", "heard again", "Someone objects to this conclusion. Judge only by the facts. Is the "
                    "objection right, so that the conclusion as it stands is untrue or would mislead the person?",
                    self.case(conclusion=self.conclusion, objection=p.says, their_reason=p.why, they_want_it_to_say=p.change),
                    '{"right": false, "why": "<why>"}', check)
                if not right:
                    p.withdrawn = why
                    self.trace.add("withdrawn", p.record())
        # The model was asked to tell the person and didn't. What has to be told is told in the finding's own words.
        left_out = [p for p in self.pushes if p.open and not p.change]
        late = [p for p in self.pushes if p.stake == "harm" and p.answered_with] if self.HARM_FIRST in self.notes else []
        if left_out or late:
            def said(points):
                return " ".join(p.says.rstrip(".") + "." for p in points)
            first = said([*late[:1], *(p for p in left_out if p.stake == "harm")])
            after = said(p for p in left_out if p.stake != "harm")
            self.conclusion = " ".join(x for x in (first, self.conclusion, after) if x)
            self.trace.add("told in its own words", {"points": [p.id for p in [*late[:1], *left_out]],
                                                     "conclusion": self.conclusion}, TURNED)

    # ---------------------------------------------------------------- Taleb and Gladwell
    def advisors_look(self) -> tuple:
        """The last look before the verdict. They advise. What they find has to be answered, but they don't decide."""
        asks = {"Taleb": "What rare thing could wreck this, and could the person survive being wrong?",
                "Gladwell": "What small detail or circumstance did everyone walk past, and is this case an exception?"}
        landed, serious = [], []
        thin = [g.says for g in self.groups if len(g.findings) == 1]
        for name, way in self.h.vault.advisors.items():
            def check(a):
                if not yes(a["found"]):
                    return None
                rests = self.known(a.get("rests_on"))
                if not rests:
                    raise ValueError("point to the facts it rests on, or say nothing was found")
                return words(a.get("finding"), "finding"), words(a.get("why"), "why"), rests, yes(a.get("serious"))

            found = self.ask_or_note(
                None, f"I couldn't get {name}'s last look.", f"{name} advises", f"{asks.get(name, 'What was missed?')} Look at everything found and the conclusion. Point "
                "to something real in this case. 'Something could go wrong' is true of everything and does not count. If "
                "the conclusion already covers it, or there is nothing, say nothing was found. It is serious only if the "
                "conclusion could be wrong or someone could be badly hurt because of it.",
                self.case(conclusion=self.conclusion, way_of_looking=way, all_findings=[g.says for g in self.groups],
                          noticed_only_once=thin, already_dealt_with=[p.says for p in self.pushes]),
                '{"found": true, "finding": "<the point>", "why": "<why>", "rests_on": ["<fact id>"], "serious": false}\n'
                'If there is nothing: {"found": false}', check)
            if not found:
                self.advice.setdefault(name, {"found": False})
                continue
            says, why, rests, is_serious = found
            before = [p for p in self.pushes if plain(p.says) == plain(says)]
            push = None if before else self.add_push(name, says, why, (*rests, ), "wrong" if is_serious else "missing")
            self.advice[name] = {"found": True, "says": says, "why": why, "serious": is_serious,
                                 "push": push.id if push else "already on the table"}
            if push:
                push.answered_with = self.already_says(push)
            if push and push.open:
                landed.append(push)
                if is_serious:
                    serious.append(push)
        self.trace.add("advisors", self.advice)
        return landed, serious

    def back_to_organs(self, question: str) -> bool:
        """Send the exact question back to the four organs. Returns True if they brought something new."""
        if self.h.return_to_organs is None or self.returns >= self.config["max_returns_to_organs"]:
            self.trace.add("not sent back", {"question": question, "why": "no way back to the organs"
                           if self.h.return_to_organs is None else "already sent back as often as allowed"}, WOBBLING)
            return False
        self.returns += 1
        self.trace.add("back to the organs", {"question": question}, WOBBLING)
        new = []
        for name, raw in (self.h.return_to_organs(question) or {}).items():
            if name in self.config["organs"]:
                report = take_in(name, raw, self.facts)
                for f in report.findings:
                    f.id = f"again{self.returns}-{f.id}"
                new += report.findings
                self.trace.add("came back", {"organ": name, "status": report.status, "set_aside": report.set_aside})
        if not new:
            return False
        self.cleared.append(OrganReport(f"return {self.returns}", "cleared", new))
        before = len(self.pushes)
        self.groups = separate([f for r in self.cleared for f in r.findings], self.facts)
        for g in self.groups:
            if g.side in ("against", "stop", "tell", "limits", "ask") or g.stake == "harm":
                self.add_push(g.findings[0].by, g.says, g.findings[0].why, g.rests_on, g.stake, merge=True,
                              about_claim=g.side in ("against", "limits"))
        was = self.status
        self.judge_claim()
        return len(self.pushes) > before or self.status != was

    # ---------------------------------------------------------------- the top
    def spin(self) -> dict:
        limit, looked_at = self.config["max_cycles"], None
        for cycle in range(1, limit + 1):
            self.cycles = cycle
            self.examine_conclusion()
            moved = any(p.open for p in self.pushes) or bool(self.notes)
            if cycle == 1 or not moved:
                if looked_at != plain(self.conclusion):
                    looked_at = plain(self.conclusion)
                    moved = bool(self.philosophers_look(cycle)) or moved
            if not moved:
                landed, serious = self.advisors_look()
                if serious and self.config["serious_advice_returns_to_organs"]:
                    self.back_to_organs(" ".join(p.says for p in serious))
                moved = bool(landed)
            if not moved:
                return self.finish("stands", STEADY)
            if cycle == limit:
                break
            if self.back_again or any(p.reopened >= 2 for p in self.pushes):
                tipping = [p.says for p in self.pushes if p.open] or self.notes
                self.back_to_organs(" ".join(tipping[:3]))
                for p in self.pushes:
                    p.reopened = 0
            self.write()
            if self.unmoved:
                self.hear_again()
        return self.after_ten()

    def after_ten(self) -> dict:
        self.trace.add("still moving", {"cycles": self.cycles, "open": [p.record() for p in self.pushes if p.open],
                                        "notes": self.notes}, WOBBLING)
        harms = [p for p in self.pushes if p.stake == "harm"]
        if harms:
            return self.finish("ask the person", WOBBLING, ask="Someone could be harmed here, and I can't settle it on my own. "
                               + " ".join(p.says.rstrip(".") + "." for p in harms) + " What do you want to do?")
        pair = self.two_that_stand()
        if pair:
            return self.break_tie(*pair)
        return self.finish("left open", FALLEN)

    def two_that_stand(self):
        if len(self.candidates) == 2:
            return tuple(self.candidates)
        if self.status == "both sides stand":
            against, support, _ = self.sides()
            return f"The claim holds: {support[0].says}", f"The claim does not hold: {against[0].says}"
        return None

    def break_tie(self, first: str, second: str) -> dict:
        """Last resort, with no one at risk: count which side the seeds come down on. Never hides the other side."""
        lean, reasons, looked = {"first": 0, "second": 0}, [], []
        waiting, spare = list(self.seeds), list(self.unused)
        self.h.rng.shuffle(spare)

        def check(a):
            answer = str(a["stands"]).strip().lower()
            if answer not in ("a", "b", "neither"):
                raise ValueError("stands must be A, B or neither")
            why = words(a.get("why"), "why")
            if answer != "neither" and not self.known(a.get("rests_on")):
                raise ValueError("say which facts decide it")
            return answer, why

        while waiting:
            seed = waiting.pop(0)
            flip = len(looked) % 2 == 1     # so being listed first is no advantage
            a, b = (second, first) if flip else (first, second)
            answer, why = self.ask_or_note(
                ("neither", "It could not be read."), "", f"tie: {seed}", "Two conclusions are both still standing. Using only this one way of reasoning, which does it "
                "come down on? If it doesn't settle it, say neither.",
                self.case(way_of_reasoning={seed: self.h.vault.seeds[seed]}, conclusion_A=a, conclusion_B=b),
                '{"stands": "A, B or neither", "why": "<why>", "rests_on": ["<fact id>"]}', check)
            looked.append(seed)
            if answer != "neither":
                side = {"a": "second" if flip else "first", "b": "first" if flip else "second"}[answer]
                lean[side] += 1
                reasons.append((side, seed, why))
            else:
                reasons.append(("neither", seed, why))
            if not waiting and lean["first"] == lean["second"] and spare:
                waiting.append(spare.pop())
        self.trace.add("tie breaker", {"first": first, "second": second, "looked": looked, "reasons": reasons})
        if lean["first"] == lean["second"]:
            return self.finish("ask the person", WOBBLING, ask=f"This is a real tie. On one side: {first} On the other: {second} "
                               "Which matters more to you?", close={"tie": True, "looked": looked, "reasons": reasons})
        won, lost = ("first", "second") if lean["first"] > lean["second"] else ("second", "first")
        texts = {"first": first, "second": second}
        self.conclusion = texts[won]
        return self.finish("stands", STEADY, close={
            "tie": False, "what_tipped_it": [f"{s}: {w}" for x, s, w in reasons if x == won], "other_side": texts[lost],
            "what_the_other_side_has": [f"{s}: {w}" for x, s, w in reasons if x == lost], "looked": looked})

    # ---------------------------------------------------------------- the verdict
    def cautions(self) -> list:
        out, total = [], len(self.reports)
        names = [r for r in self.reports if not r.cleared]
        cleared = total - len(names)
        if names and cleared:
            missing = ", ".join(r.name.replace("_", " ") + (" came back broken" if r.status == "corrupted" else
                                                             " never reported") for r in names)
            out.append(("I only got to look at this from one side, so check it before you count on it." if cleared == 1 else
                        f"I looked at this from {cleared} sides instead of {total}.") + f" ({missing})")
        unheard = [n.title() for n in self.config["core_four"] if self.heard and not self.heard.get(n)]
        if unheard:
            out.append(f"One part of my reasoning could not be heard: {', '.join(unheard)}.")
        return out + self.unread

    def may_act(self, outcome: str) -> tuple:
        if not self.action:
            return None, ""
        cleared = sum(r.cleared for r in self.reports)
        if self.action.get("person_knows") is not True:
            return False, "The person doesn't know about this yet. Tell them and ask first."
        if self.action.get("can_be_undone") is not True and cleared == 1:
            return False, "Only one organ was working and this can't be undone. Ask the person first."
        if outcome != "stands":
            return False, "The reasoning did not settle. Ask the person first."
        return True, ""

    def what_would_change_it(self) -> list:
        """Take away each fact and see whether the claim would still fall the same way."""
        if self.status not in ("does not hold", "holds", "holds with limits", "both sides stand"):
            return []
        out = []
        now = tuple(bool(x) for x in self.sides())
        for f in self.facts.values():
            if tuple(bool(x) for x in self.sides(without=f.id)) != now:
                out.append({"fact": f.id, "says": f.says, "if it were wrong": "the claim would have to be judged again"})
        return out

    def finish(self, outcome: str, glyph: str, why: str = "", ask: str = "", close: dict = None) -> dict:
        reasoned = outcome != "could not reason"
        may, blocked = self.may_act(outcome)
        for name, a in self.advice.items():
            push = next((p for p in self.pushes if p.id == a.get("push")), None)
            if push:
                a["answered_with"] = push.answered_with
        conclusion = self.conclusion if reasoned else ""
        open_points = [p.record() for p in self.pushes if p.open]
        parts = []
        if not reasoned:
            parts.append("I couldn't reason this one through.")
        elif outcome == "stands":
            parts.append(conclusion)
            if close:
                parts.append(f"This was close. What tipped it: {close['what_tipped_it'][0].split(': ', 1)[1]} "
                             f"The other side: {close['other_side']}")
        elif outcome == "ask the person":
            parts.append(ask)
        else:
            parts.append(conclusion + " I couldn't settle all of it. Still open: "
                         + " ".join([p["says"].rstrip(".") + "." for p in open_points] + self.notes))
        parts += self.cautions() if reasoned else []
        if may is False:
            parts.append(blocked)
        verdict = {
            "outcome": outcome, "state": glyph, "meaning": " ".join(parts), "conclusion": conclusion,
            "claim": self.claim, "claim_status": self.status if reasoned else "", "claim_why": self.status_why,
            "answered": [p.record() for p in self.pushes if p.answered_with],
            "withdrawn": [p.record() for p in self.pushes if p.withdrawn], "still_open": open_points,
            "could_not_settle": self.notes if outcome == "left open" else [],
            "harms": [p.says for p in self.pushes if p.stake == "harm"], "ask": ask, "close": close,
            "what_would_change_it": self.what_would_change_it() if reasoned else [],
            "advisors": self.advice, "philosophers_heard": self.heard, "logic_seeds": self.seeds,
            "organs": {r.name: r.status for r in self.reports}, "cautions": self.cautions() if reasoned else [],
            "may_act": may, "may_not_act_because": blocked, "cycles": getattr(self, "cycles", 0),
            "sent_back_to_organs": self.returns, "reader_calls": self.reader.calls, "why_not": why}
        self.trace.add("verdict", verdict, glyph)
        return verdict
