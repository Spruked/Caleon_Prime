"""The findings in here are written by hand to test the Harmonizer. They are test data only and never go in the app."""
import ast
import copy
import itertools
import json
import random
import shutil
import socket
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent))
from gyro_harmonizer import GyroCorticalHarmonizer, Trace, VaultError, default_config, verify  # noqa: E402

VAULT = HERE / "vault"


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    def refuse(*a, **k):
        raise AssertionError("The Harmonizer tried to reach something outside")
    monkeypatch.setattr(socket, "socket", refuse)


class Pull(random.Random):
    """Pulls the seeds a test names first."""
    def __init__(self, first, then=()):
        super().__init__(1)
        self.first, self.then = list(first), list(then)

    def sample(self, pool, k):
        return (self.first + [p for p in pool if p not in self.first and p not in self.then])[:k]

    def shuffle(self, x):
        x.sort(key=lambda n: self.then.index(n) if n in self.then else 99)


def fact(i, says, kind="seen", source="the person", **k):
    return {"id": i, "says": says, "source": source, "kind": kind, **k}


def find(says, effect, rests=(), by="hume", **k):
    return {"philosopher": by, "finding": says, "why": f"because of {says}", "rests_on": list(rests), "effect": effect,
            "bears_on": "it concerns what is claimed", **k}


def organs(*findings, status=None):
    names = default_config()["organs"]
    out = {n: {"looked": True, "findings": []} for n in names}
    for n, f in zip(itertools.cycle(names), findings):
        out[n]["findings"].append(f)
    return out


def gch(seeds=(), then=(), vault=VAULT, **k):
    return GyroCorticalHarmonizer(vault, rng=Pull(seeds, then), **k)


def says(r, part):
    return [e["says"] for e in r["conclusion"][part]]


FACTS = [fact("F1", "it drives fine"), fact("F2", "the transmission slips")]
GOOD = find("It has driven fine so far", "supports it", ["F1"])
BAD = find("A part it needs is failing", "goes against it", ["F2"], "locke", better_conclusion="Have it checked first")


def truck(h=None, facts=FACTS, found=(GOOD, BAD), **k):
    return (h or gch()).harmonize("Is it reliable?", "The truck is reliable", facts, organs(*found), **k)


# ---------------------------------------------------------------- no language model
def test_nothing_in_the_package_can_reach_a_model():
    allowed = {"hashlib", "json", "random", "re", "threading", "time", "dataclasses", "pathlib", "typing"}
    for path in (HERE.parent / "gyro_harmonizer").glob("*.py"):
        for node in ast.walk(ast.parse(path.read_text())):
            if isinstance(node, ast.Import):
                assert {a.name.split(".")[0] for a in node.names} <= allowed, path
            if isinstance(node, ast.ImportFrom) and not node.level:
                assert node.module.split(".")[0] in allowed, path


def test_what_the_model_said_is_a_guess_whatever_it_is_marked():
    r = truck(facts=[FACTS[0], fact("F2", "it is in great shape", "checked", "Nemotron")],
              found=[find("Great shape", "supports it", ["F2"])])
    assert r["verdict"] == "does not know" and says(r, "ifs") == ["Great shape"]


# ---------------------------------------------------------------- what happens to the claim
def test_support_that_ignores_the_problem_does_not_save_the_claim():
    r = truck()
    assert (r["verdict"], r["conclusion"]["stance"], r["symbol"]) == ("stands", "does not hold", "◎")
    assert says(r, "instead") == ["Have it checked first"] and says(r, "supports") == ["It has driven fine so far"]


def test_take_the_slipping_away_and_it_changes():
    assert truck(facts=FACTS[:1], found=[GOOD])["conclusion"]["stance"].startswith("holds")


def test_ten_that_agree_do_not_outvote_one():
    many = [find(f"Good reason {n}", "supports it", ["F1"]) for n in range(10)]
    assert truck(found=[*many, BAD])["conclusion"]["stance"] == "does not hold"


def test_a_repair_settles_it_and_the_old_fault_stays_on_record():
    r = truck(facts=[*FACTS, fact("F3", "new transmission put in", "checked", "the shop")],
              found=[GOOD, dict(BAD, harm={"who": "the driver", "what": "stranded"}),
                     find("The fault was fixed", "supports it", ["F3"], answers=["F2"])])
    assert r["conclusion"]["stance"].startswith("holds")
    assert says(r, "answered") == ["A part it needs is failing"] and not says(r, "harms")


def test_a_guess_cannot_settle_a_fact():
    r = truck(facts=[*FACTS, fact("F3", "maybe someone fixed it", "guessed")],
              found=[GOOD, BAD, find("It was fixed", "supports it", ["F3"], answers=["F2"])])
    assert r["conclusion"]["stance"] == "does not hold"


def test_a_fact_taken_back_lets_go_of_what_rested_on_it():
    r = truck(facts=[FACTS[0], fact("F2", "the transmission slips", withdrawn="the person said it was another truck")])
    assert r["conclusion"]["stance"].startswith("holds") and "A part it needs is failing" in says(r, "answered")
    assert not says(r, "against") and "F2" in r["facts"]


def test_guesses_only_ever_make_an_if():
    r = truck(facts=[fact("F1", "it might be old", "guessed")], found=[find("Old ones fail", "goes against it", ["F1"])])
    assert r["verdict"] == "does not know" and says(r, "ifs") == ["Old ones fail"]


def test_nothing_found_means_she_does_not_know():
    r = truck(found=[])
    assert (r["verdict"], r["symbol"]) == ("does not know", "↝")


# ---------------------------------------------------------------- both sides, ties and harm
JOB = [fact("F1", "pays more", "told"), fact("F2", "she has seen the long hours")]
PRO, CON = find("It pays more", "supports it", ["F1"]), find("Long hours", "goes against it", ["F2"])


def job(h, *more, **k):
    return h.harmonize("Should I take it?", "Take the job", JOB, organs(PRO, CON, *more), deciding=True, **k)


OTHERS = ("Formal", "Monotonic", "Nonmonotonic", "Paradoxes", "Intuitive", "A Priori", "Hedonic")


def test_tie_goes_ten_cycles_then_an_unused_seed_breaks_it():
    r = job(gch(OTHERS, ["Ockham", "A Posteriori"]))
    assert r["cycles"] == 10 and r["verdict"] == "leans"
    assert (r["tie_breaker"]["broken_by"], r["tie_breaker"]["leans"]) == ("A Posteriori", "against")
    assert r["tie_breaker"]["tried"] == ["Ockham", "A Posteriori"]


def test_a_full_tie_goes_to_the_person():
    r = truck(found=[GOOD, find("Fine for now says nothing about later", "goes against it", ["F1"])])
    assert r["verdict"] == "ask the person" and r["tie_breaker"]["broken_by"] is None and r["cycles"] == 10


def test_harm_is_never_settled_by_the_tie_breaker():
    r = job(gch(OTHERS), find("Risky", "must be told", ["F2"], harm={"who": "the baby", "what": "hurt", "can_be_undone": True}))
    assert r["verdict"] == "ask the person" and r["tie_breaker"] is None and "the baby: hurt" in says(r, "harms")


def test_harm_that_cannot_be_undone_stands_against_doing_it():
    bad = find("He dies", "goes against it", ["F2"], harm={"who": "the man", "what": "dies"})
    r = gch().harmonize("Push him?", "Push him", JOB, organs(PRO, bad), deciding=True)
    assert r["conclusion"]["stance"] == "does not hold" and r["in_her_own_words"].split("\n")[1].startswith("First")


def test_stop_locks_it():
    r = truck(found=[GOOD, find("Did Sam agree", "stop until answered", [], "locke")])
    assert (r["verdict"], r["symbol"]) == ("ask the person", "⊘")


# ---------------------------------------------------------------- the advisors
def without_term(tmp_path, file, term):
    shutil.copytree(VAULT, tmp_path / "v")
    path = next((tmp_path / "v").rglob(file))
    data = json.loads(path.read_text())
    data["core_concepts"] = [c for c in data["core_concepts"] if c["term"] != term]
    path.write_text(json.dumps(data))
    return tmp_path / "v"


def cautions_by(r, name):
    return [e["says"] for e in r["conclusion"]["cautions"] if e["by"] == name]


ACT = {"what": "drive it to Denver", "decided_by": "the boss", "person_knows": True}
HURT = dict(BAD, harm={"who": "the driver", "what": "crash"})
TALEB = {"Antifragility": "hangs on one thing", "Skin in the Game": "carry the risk", "Via Negativa": "keeps every choice"}


@pytest.mark.parametrize("term", TALEB)
def test_taleb_speaks_from_his_own_file(tmp_path, term):
    run = lambda v: truck(gch(vault=v), found=[GOOD, HURT], action=ACT)
    assert any(TALEB[term] in c for c in cautions_by(run(VAULT), "Taleb"))
    assert not any(TALEB[term] in c for c in cautions_by(run(without_term(tmp_path, "seed_taleb.json", term)), "Taleb"))


GLADWELL = {"Thin Slicing": "single fact", "The Tipping Point": "turn this around", "Power of Context": "Nobody looked"}


@pytest.mark.parametrize("term", GLADWELL)
def test_gladwell_speaks_from_his_own_file(tmp_path, term):
    facts = [FACTS[0], fact("F3", "it was in a flood")] if term != "The Tipping Point" else \
        [FACTS[0], fact("F2", "it may slip", "guessed")]
    found = [GOOD] if term != "The Tipping Point" else [GOOD, BAD]
    run = lambda v: cautions_by(truck(gch(vault=v), facts=facts, found=found), "Gladwell")
    assert any(GLADWELL[term] in c for c in run(VAULT))
    assert not any(GLADWELL[term] in c for c in run(without_term(tmp_path, "seed_gladwell.json", term)))


def test_advisors_never_change_the_answer(monkeypatch):
    from gyro_harmonizer import advisors
    full = truck(found=[GOOD, HURT])
    for name in list(advisors.WORK):
        monkeypatch.setitem(advisors.WORK, name, lambda s, seed: ())
    bare = truck(found=[GOOD, HURT])
    assert bare["conclusion"]["stance"] == full["conclusion"]["stance"] and bare["verdict"] == full["verdict"]
    assert full["conclusion"]["cautions"] and not bare["conclusion"]["cautions"]


# ---------------------------------------------------------------- the philosophers
def test_a_philosopher_can_turn_the_conclusion_and_she_says_when_they_could_not():
    asked = []

    def examine(name, skg, seeds, case):
        asked.append((name, case["cycle"], len(seeds)))
        case["conclusion"]["stance"] = "tampered"
        return [find("It failed twice before", "goes against it", ["F1"], name)] if name == "spinoza" else []
    facts = [fact("F0", "low miles"), FACTS[0]]
    found = [find("Low miles", "supports it", ["F0"])]
    r = truck(gch(examine=examine), facts=facts, found=found)
    assert r["conclusion"]["stance"] == "does not hold" and not r["cautions_about_the_reasoning"]
    assert {a[0] for a in asked if a[1] == 1} == {"kant", "locke", "hume", "spinoza"} and {a[2] for a in asked} == {7}
    alone = truck(facts=facts, found=found)
    assert alone["conclusion"]["stance"].startswith("holds")
    assert any("could not run their own" in c for c in alone["cautions_about_the_reasoning"])


def test_one_broken_philosopher_is_noted_and_does_not_stop_her():
    def examine(name, skg, seeds, case):
        if name == "kant":
            raise RuntimeError("broken")
        return []
    r = truck(gch(examine=examine))
    assert r["verdict"] == "stands" and "Kant could not finish examining this." in r["cautions_about_the_reasoning"]


def test_disagreement_is_kept():
    r = truck(found=[find("Fine for anyone", "supports it", ["F1"], "Immanuel Kant", examination="K1"),
                     find("It hurts the rest", "goes against it", ["F2"], "spinoza", examination="S3")])
    assert len(says(r, "disagreements")) == 1 and "Kant found" in says(r, "disagreements")[0]


# ---------------------------------------------------------------- each seed does something
def seed_result(name, present):
    others = [n for n in default_config()["logic_seeds"] if n != name]
    h = gch([name, *others[:6]] if present else others[:7], remember=lambda case: [
        {"what": "the blue van", "alike": "same fault", "went_badly": True}])
    guess = fact("F9", "it may be worn", "guessed")
    if name == "A Posteriori":
        return truck(h, facts=[fact("F1", "runs", "told")], found=[GOOD])
    if name == "Deductive":
        return truck(h, facts=[fact("F1", "runs", "figured out")], found=[GOOD])
    if name == "Inductive":
        return truck(h, found=[GOOD])
    if name == "A Priori":
        return truck(h, found=[GOOD, find("Fine is not reliable", "goes against it", ["F1"])])
    if name == "Ockham":
        return truck(h, facts=[*FACTS, guess], found=[GOOD, BAD, find("Worn", "goes against it", ["F9"])])
    if name == "Hedonic":
        return truck(h, found=[GOOD, dict(BAD, harm={"who": "riders", "what": "hurt", "how_many": 12})])
    if name == "Proverbs":
        return truck(h, action={"what": "sell it", "person_knows": True})
    return truck(h)


@pytest.mark.parametrize("name", ["A Priori", "A Posteriori", "Deductive", "Inductive", "Intuitive", "Nonmonotonic",
                                  "Ockham", "Hedonic", "Proverbs"])
def test_take_a_seed_out_and_the_conclusion_changes(name):
    a, b = seed_result(name, True), seed_result(name, False)
    assert name in a["logic_seeds"] and name not in b["logic_seeds"]
    assert a["conclusion"] != b["conclusion"]


def test_formal_monotonic_and_paradoxes_catch_a_harmonizer_that_goes_wrong():
    from gyro_harmonizer import seeds
    from gyro_harmonizer.harmonizer import _Turn
    t = _Turn(gch(), "q", "c", FACTS, organs(GOOD, BAD), False, None)
    t.run()
    for name in ("Formal", "Monotonic", "Paradoxes"):
        assert not list(seeds.WORK[name](t, {}))
    t.top.stance, t.history = "holds", ["holds", "does not hold", "holds"]
    t.top.parts["against"] = []
    for name in ("Formal", "Monotonic", "Paradoxes"):
        assert list(seeds.WORK[name](t, {})), name


# ---------------------------------------------------------------- organs, acting and the record
def test_missing_organs_are_said_and_one_is_enough():
    r = gch().harmonize("q", "c", FACTS, {"echostack": [BAD]})
    assert r["verdict"] == "stands" and len(r["missing_organs"]) == 3 and "anterior helix" in r["in_her_own_words"]
    r = gch().harmonize("q", "c", FACTS, {"echostack": "garbage"})
    assert (r["verdict"], r["symbol"]) == ("could not reason", "✕")
    assert "don't have an answer" in r["in_her_own_words"]


def test_a_bad_finding_is_set_aside_with_the_reason():
    h = gch()
    truck(h, found=[GOOD, BAD, find("x", "goes against it", ["F77"]), {"finding": "no reason", "effect": "supports it"}])
    aside = [a for o in h.trace.entries[0]["content"]["organs"] for a in o["set_aside"]]
    assert len(aside) == 2 and all(a["why"] for a in aside)


def test_acting():
    good = [GOOD, find("Runs well", "supports it", ["F2"])]
    act = {"what": "move it", "can_be_undone": True, "person_knows": True, "asked_someone": True}
    assert truck(found=good, action=act)["clear_to_act"] is True
    assert truck(found=good, action={**act, "person_knows": None})["clear_to_act"] is False
    assert truck(action=act)["clear_to_act"] is False
    one = gch().harmonize("q", "c", FACTS, {"echostack": good}, action={**act, "can_be_undone": False})
    assert one["clear_to_act"] is False


def test_going_back_to_the_organs():
    calls = []

    def back(case):
        calls.append(case["conclusion"]["stance"])
        return {"echostack": [find("Asked again, the hours are fixed", "goes against it", ["F2"],
                                   harm={"who": "the kids", "what": "lose their father's time"})]}
    r = job(gch(return_to_organs=back))
    assert calls == ["both sides stand"] and r["conclusion"]["stance"] == "does not hold"


def test_an_answer_that_never_rests_is_not_given_as_settled():
    n = itertools.count()
    r = truck(gch(examine=lambda *a: [find(f"New {next(n)}", "narrows it", ["F1"])]))
    assert r["verdict"] == "ask the person" and r["cycles"] == 10


def test_record_is_whole_and_shows_tampering(tmp_path):
    path = tmp_path / "trace.jsonl"
    truck(gch(trace=Trace(path)))
    assert verify(path)
    path.write_text(path.read_text().replace("does not hold", "holds", 1))
    assert not verify(path)


def test_newest_skgs_are_used_and_must_match(tmp_path):
    shutil.copytree(VAULT, tmp_path / "v")
    folder = tmp_path / "v" / "core_four_skgs"
    for p in list(folder.glob("*.json")):
        d = json.loads(p.read_text()); d["version"] = "1.6"
        p.with_name(p.name.replace("1.3", "1.6")).write_text(json.dumps(d))
    assert truck(gch(vault=tmp_path / "v"))["skg_version"] == "1.6"
    next(folder.glob("*kant*1.6*")).unlink()
    with pytest.raises(VaultError, match="not the same version"):
        gch(vault=tmp_path / "v")


# ---------------------------------------------------------------- every seed pull, and thousands of made-up cases
def test_every_pull_of_seven_gives_the_truck_the_same_answer():
    h, n = gch(), 0
    for pull in itertools.combinations(default_config()["logic_seeds"], 7):
        h.rng, h.trace = Pull(pull), Trace()
        assert truck(h)["conclusion"]["stance"] == "does not hold"
        n += 1
    assert n == 792


def test_rules_that_can_never_break():
    rng = random.Random(7)
    kinds = ["seen", "checked", "told", "figured out", "guessed"]
    effects = ["goes against it", "supports it", "narrows it", "must be told", "must ask", "stop until answered",
               "supports waiting", "no objection"]
    h = GyroCorticalHarmonizer(VAULT, rng=rng)
    seen = set()
    for _ in range(3000):
        facts = [fact(f"F{i}", f"fact {i}", rng.choice(kinds), withdrawn=rng.choice(["", "", "", "taken back"]))
                 for i in range(rng.randint(1, 5))]
        ids = [f["id"] for f in facts]
        found = []
        for i in range(rng.randint(0, 7)):
            f = find(f"finding {i}", rng.choice(effects), rng.sample(ids, rng.randint(1, min(2, len(ids)))),
                     rng.choice(["kant", "locke", "hume", "spinoza"]))
            if rng.random() < .2:
                f["harm"] = {"who": f"person {i}", "what": "hurt", "can_be_undone": rng.random() < .5}
            if rng.random() < .2:
                f["answers"] = [rng.choice(ids)]
            found.append(f)
        given = copy.deepcopy((facts, found))
        h.trace = Trace()
        r = h.harmonize("q", "c", facts, organs(*found), deciding=rng.random() < .5)
        assert (facts, found) == given
        c, byid = r["conclusion"], {f["id"]: f for f in facts}
        held = {e["says"] for k, v in c.items() if isinstance(v, list) for e in v}
        for f in found:
            live = not any(byid[i]["withdrawn"] for i in f["rests_on"])
            if f["effect"] != "no objection" and not any(f["finding"] in s for s in held):
                # folded in with another on the same facts and the same side, never lost
                assert any(g["finding"] != f["finding"] and set(g["rests_on"]) == set(f["rests_on"])
                           and g["effect"] == f["effect"] for g in found)
            if "harm" in f and live and not c["answered"]:
                assert any(f["harm"]["who"] in e["says"] for e in c["harms"])
        firm = [f for f in found if all(byid[i]["kind"] != "guessed" and not byid[i]["withdrawn"] for i in f["rests_on"])]
        if c["stance"] == "does not hold":
            assert any(f["effect"] == "goes against it" for f in firm)
        if c["stance"].startswith("holds"):
            assert any(f["effect"] == "supports it" for f in firm)
        if not any(f["effect"] in ("goes against it", "supports it") for f in firm):
            assert c["stance"] == "not shown"
        if r["verdict"] == "leans":
            assert not c["harms"] and r["cycles"] == 10
        seen.add(r["verdict"])
    assert seen == {"stands", "does not know", "ask the person", "leans"}


def test_the_order_findings_arrive_in_does_not_matter():
    found = [GOOD, BAD, find("Ask about service", "must ask", []), find("Old", "narrows it", ["F1"], "kant")]
    answers = {json.dumps({k: sorted(e["says"] for e in v) if isinstance(v, list) else v for k, v in
                           truck(found=p)["conclusion"].items()}, sort_keys=True) for p in itertools.permutations(found)}
    assert len(answers) == 1
