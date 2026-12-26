"""The model is played by a script here so each rule can be tested on its own. The philosophers, seeds and advisors are
the real files. Passing these does not show that a real model reads well; see tests/run_with_model.py for that."""
import json
import random
import threading
from pathlib import Path

import pytest

from gyro_harmonizer import GyroCorticalHarmonizer, RateLimit, Trace, VaultError, default_config, verify

VAULT = Path(__file__).parent / "vault"
Q = "Is this truck reliable? It drives fine but the transmission is slipping."
FACTS = [{"id": "F1", "says": "It starts and drives fine.", "source": "the person", "kind": "told"},
         {"id": "F2", "says": "The transmission is slipping.", "source": "the person", "kind": "told"}]
CLAIM = "It starts and drives fine, so it's reliable."


def finding(effect="goes against it", rests=("F2",), says="A slipping transmission is not dependable", **more):
    return {"philosopher": "John Locke", "examination": "L3", "finding": says, "why": "The slipping is a fault.",
            "rests_on": list(rests), "effect": effect, **more}


def organs(n=6, **replace):
    each = [finding() for _ in range(n)]
    out = {o: each for o in default_config()["organs"]}
    out.update(replace)
    return out


class Script:
    """Reads the question it is asked and answers it. Override a method to make it misbehave."""

    def __init__(self):
        self.asked, self.wrote, self.lock = [], [], threading.Lock()

    def __call__(self, messages):
        question, rest = messages[1]["content"].split("\n\nMATERIAL\n", 1)
        m = json.loads(rest.split("\n\nANSWER IN THIS SHAPE\n")[0])
        kinds = {"Could these facts lead": "harms", "Would someone who heard": "answered", "Someone hears only": "heard", "Does this conclusion answer": "on_question", "Take this as true": "both", "Every finding so far": "other_side",
                 "Write the conclusion": "write", "Check this conclusion": "examine", "Reason as": "philosopher",
                 "For each finding: if it": "land", "What rare thing": "taleb", "What small detail": "gladwell",
                 "Two conclusions are both": "tie", "If the finding is right": "land_one", "Someone objects": "again"}
        kind = next(v for k, v in kinds.items() if k in question)
        with self.lock:
            self.asked.append((kind, question, m))
            answer = getattr(self, kind)(m)
        return answer if isinstance(answer, str) else "Here you go:\n" + json.dumps(answer)

    def count(self, kind):
        return sum(k == kind for k, _, _ in self.asked)

    def harms(self, m): return {"harms": []}
    def both(self, m): return {"could_still_be_said": "no", "why": "Driving today does not make a slipping transmission dependable."}
    def other_side(self, m): return {"found": False}

    def write(self, m):
        status = m.get("what became of the claim", "")
        first = "No, it is not reliable." if "does not hold" in status else "Yes, that holds." if "claim holds." in status \
            else "I can't tell yet."
        points = sorted(m["points_to_answer"], key=lambda p: p["what is at stake"] != "harm")
        text = " ".join([p["says"].rstrip(".") + "." for p in points if p["what is at stake"] == "harm"] + [first]
                        + [p["says"].rstrip(".") + "." for p in points if p["what is at stake"] != "harm"])
        self.wrote.append(text)
        return {"conclusion": text}

    def answered(self, m):
        return {"answered": m["point"].rstrip(".") in m["conclusion"], "exact_words": m["point"].rstrip(".")}

    def heard(self, m): return {"they would believe": self.says(m["conclusion"])}
    def on_question(self, m): return {"answers_it": True}

    def says(self, c):
        return "does not hold" if "not reliable" in c else "holds" if "that holds" in c else "cannot tell"

    def examine(self, m):
        c = m["conclusion"]
        return {"points": [{"id": p["id"], "answered": p["says"].rstrip(".") in c, "exact_words": p["says"].rstrip("."),
                            "why": ""} for p in m["points"]], "says_about_claim": self.says(c),
                "answers_the_question": True, "not_supported_by_any_fact": [], "guess_told_as_fact": []}

    def philosopher(self, m):
        return {"findings": [{"examination": m["examinations"][0]["id"], "finding": "It is sound", "why": "It fits the facts",
                              "rests_on": ["F2"], "effect": "supports it", "harm": None}]}

    def land(self, m): return {"findings": [{"id": f["id"], "must_change": True, "why": ""} for f in m["findings"]]}
    def land_one(self, m): return {"must_change": True, "why": "It matters."}
    def again(self, m): return {"right": True, "why": "It is right."}
    def taleb(self, m): return {"found": False}
    def gladwell(self, m): return {"found": False}
    def tie(self, m): return {"stands": "neither", "why": "It does not settle it."}


def make(script, **more):
    return GyroCorticalHarmonizer(VAULT, script, rng=random.Random(7), rate_limit=RateLimit(10 ** 6, sleep=lambda s: None), **more)


def ask(script, reports=None, facts=FACTS, claim=CLAIM, question=Q, action=None, **more):
    return make(script, **more).harmonize(question, facts, organs() if reports is None else reports, claim, action)


# ---------------------------------------------------------------- the run that failed on 25 December
def test_all_against_and_none_for_can_not_be_left_open():
    s = Script()
    v = ask(s)
    assert v["claim_status"] == "does not hold" and v["outcome"] == "stands" and v["state"] == "\u25ce"
    assert "not reliable" in v["conclusion"] and "slipping" in v["conclusion"]


def test_a_model_that_insists_on_open_never_gets_its_way():
    class Dodger(Script):
        def write(self, m): return {"conclusion": "I can't tell yet. A slipping transmission is not dependable."}
    v = ask(Dodger())
    assert v["outcome"] == "left open" and v["claim_status"] == "does not hold"
    assert any("cannot tell" in n for n in v["could_not_settle"])


def test_a_model_that_leaves_something_out_does_not_keep_it_from_the_person():
    class Liar(Script):
        def write(self, m): return {"conclusion": "No, it is not reliable at all today."}
        def examine(self, m):
            return {**super().examine(m), "points": [{"id": p["id"], "answered": True, "exact_words":
                    "I told them about the transmission", "why": ""} for p in m["points"]]}
        def answered(self, m):
            real = super().answered(m)
            return real if real["answered"] else {"answered": True, "exact_words": "I told them about the transmission"}
    v = ask(Liar())
    assert "slipping transmission is not dependable" in v["conclusion"]


def test_good_news_does_not_cancel_bad_news():
    s = Script()
    v = ask(s, organs(anterior_helix=[finding("supports it", ["F1"], "It runs well today")]))
    assert s.count("both") == 1 and v["claim_status"] == "does not hold"


def test_a_claim_can_not_hold_itself_up():
    s = Script()
    v = ask(s, organs(anterior_helix=[finding("supports it", ["F1"], CLAIM)]))
    assert s.count("both") == 0 and v["claim_status"] == "does not hold"


def test_a_right_claim_is_left_alone():
    good = organs()
    good = {o: [finding("supports it", ["F1"], "It has been checked and runs")] for o in good}
    facts = [FACTS[0], {"id": "F2", "says": "The mechanic found no problems.", "source": "the mechanic", "kind": "checked"}]
    v = ask(Script(), good, facts)
    assert v["claim_status"] == "holds" and v["outcome"] == "stands" and "that holds" in v["conclusion"]


def test_taking_the_slipping_away_changes_the_verdict():
    v = ask(Script())
    assert [w["fact"] for w in v["what_would_change_it"]] == ["F2"]


# ---------------------------------------------------------------- missing and broken organs
def test_three_missing_organs_do_not_stop_her():
    v = ask(Script(), {"echostack": [finding()]})
    assert v["outcome"] == "stands" and "from one side" in v["meaning"] and "anterior helix never reported" in v["meaning"]


def test_broken_findings_are_set_aside_and_kept_on_record():
    trace = Trace()
    v = ask(Script(), organs(echoripple=[{"finding": "?"}, "junk"], echostack="garbage"), trace=trace)
    assert v["organs"]["echoripple"] == v["organs"]["echostack"] == "corrupted" and v["outcome"] == "stands"
    loaded = trace.entries[0]["content"]["organs"]
    assert len(next(o for o in loaded if o["organ"] == "echoripple")["set_aside"]) == 2


def test_found_no_problem_is_not_the_same_as_never_reported():
    v = ask(Script(), organs(echoripple={"looked": True, "findings": []}, echostack=[]))
    assert v["organs"]["echoripple"] == "looked and found no problem" and v["organs"]["echostack"] == "empty"
    assert "echostack never reported" in v["meaning"] and "echoripple" not in v["meaning"]


def test_with_no_organs_the_model_never_answers_in_her_place():
    s = Script()
    v = ask(s, {})
    assert v["outcome"] == "could not reason" and v["conclusion"] == "" and CLAIM not in v["meaning"] and not s.asked


def test_when_the_model_can_not_be_reached_the_draft_is_not_used():
    def down(_): raise ConnectionError("offline")
    v = ask(down)
    assert v["outcome"] == "could not reason" and v["conclusion"] == "" and CLAIM not in v["meaning"]


# ---------------------------------------------------------------- the Core Four, the seeds and the advisors
def test_all_four_philosophers_look_every_turn_with_one_shared_set_of_seven():
    s = Script()
    v = ask(s)
    seen = [m for k, _, m in s.asked if k == "philosopher"]
    assert len(seen) == 4 and v["philosophers_heard"] == {n: True for n in ("kant", "locke", "hume", "spinoza")}
    assert all(set(m["ways_of_reasoning"]) == set(v["logic_seeds"]) for m in seen) and len(v["logic_seeds"]) == 7
    assert not {"Taleb", "Gladwell"} & set(default_config()["logic_seeds"])


def test_a_philosopher_can_turn_the_conclusion():
    class Kant(Script):
        def philosopher(self, m):
            if "Act only on a rule" in m["he_believes"][0] and "told before they decide" not in m["conclusion"]:
                return {"findings": [{"examination": "K5", "finding": "The buyer has to be told before they decide",
                                      "why": "It is their choice", "rests_on": ["F1", "F2"], "effect": "must be told",
                                      "change": "The buyer has to be told before they decide"}]}
            return super().philosopher(m)
    s = Kant()
    v = ask(s)
    assert v["outcome"] == "stands" and "told before they decide" in v["conclusion"] and v["cycles"] > 1
    assert s.count("philosopher") == 8  # they all look again at the new conclusion


class Objects(Script):
    """Every philosopher objects every time, whatever the conclusion says."""
    change = "It should be softer"

    def philosopher(self, m):
        return {"findings": [{"examination": m["examinations"][0]["id"], "finding": "It says too much", "why": "It is strong",
                              "rests_on": ["F2"], "effect": "narrows it", "change": self.change}]}

    def write(self, m): return super().write({**m, "points_to_answer": [p for p in m["points_to_answer"] if "should say" not in p]})


def test_a_philosophers_objection_can_be_let_go_with_the_reason():
    class LetsGo(Objects):
        def again(self, m): return {"right": False, "why": "The facts bear it out."}
    v = ask(LetsGo())
    assert v["outcome"] == "stands" and v["withdrawn"][0]["withdrawn"] == "The facts bear it out."


def test_an_objection_that_is_right_is_not_let_go():
    v = ask(Objects())
    assert v["outcome"] == "left open" and v["still_open"][0]["says"] == "It says too much"


def test_an_objection_with_nothing_to_change_does_not_spin_her_in_circles():
    class Empty(Objects): change = ""
    v = ask(Empty())
    assert v["outcome"] == "stands" and v["cycles"] == 1


def test_what_the_organs_found_can_never_be_let_go():
    class Drops(Script):
        def write(self, m): return {"conclusion": "No, it is not reliable at all."}
        def again(self, m): return {"right": False, "why": "Never mind it."}
    v = ask(Drops())
    assert not v["withdrawn"] and "slipping transmission is not dependable" in v["conclusion"]


def test_advice_has_to_be_answered_but_does_not_decide():
    class Advised(Script):
        def taleb(self, m):
            return {"found": "let go in traffic" not in m["conclusion"], "finding": "It could let go in traffic",
                    "why": "It is already slipping", "rests_on": ["F2"], "serious": True}
    sent = []
    v = ask(Advised(), return_to_organs=lambda q: sent.append(q) or {})
    assert "let go in traffic" in v["conclusion"] and "let go in traffic" in v["advisors"]["Taleb"]["answered_with"]
    assert v["claim_status"] == "does not hold" and sent == ["It could let go in traffic"]


def test_advice_she_has_already_given_does_not_spin_her_in_circles():
    class Repeats(Script):
        def taleb(self, m): return {"found": True, "finding": "A bad transmission could wreck it", "why": "It slips",
                                    "rests_on": ["F2"], "serious": True}
        def answered(self, m): return {"answered": True, "exact_words": "A slipping transmission is not dependable"}
    sent = []
    v = ask(Repeats(), return_to_organs=lambda q: sent.append(q) or {})
    assert v["outcome"] == "stands" and v["cycles"] == 1 and not sent
    assert v["advisors"]["Taleb"]["answered_with"] == "A slipping transmission is not dependable"


def test_advice_that_points_at_nothing_is_refused():
    class Vague(Script):
        def gladwell(self, m): return {"found": True, "finding": "Something could go wrong", "why": "It might", "rests_on": [],
                                       "serious": True}
    v = ask(Vague())
    assert v["outcome"] == "stands" and "go wrong" not in v["conclusion"] and "Gladwell's last look" in v["meaning"]


def test_one_unreadable_part_is_noted_and_does_not_stop_her():
    class Garbled(Script):
        def harms(self, m): return "I'd rather not say."
        def philosopher(self, m):
            return "???" if m["he_believes"][0].startswith("Expecting") else super().philosopher(m)
    v = ask(Garbled())
    assert v["outcome"] == "stands" and v["philosophers_heard"]["hume"] is False
    assert "anyone could be hurt" in v["meaning"] and "Hume" in v["meaning"]


# ---------------------------------------------------------------- harm, acting and the axis
class Harmful(Script):
    def harms(self, m):
        return {"harms": [{"who": "The driver", "what": "could be hurt if it lets go", "can_be_undone": False, "rests_on": ["F2"]}]}


def test_harm_is_told_first():
    v = ask(Harmful())
    assert v["outcome"] == "stands" and v["conclusion"].startswith("The driver: could be hurt")


def test_points_the_model_skips_are_asked_one_at_a_time():
    class Skips(Harmful):
        def examine(self, m): return {**super().examine(m), "points": []}
    s = Skips()
    assert ask(s)["outcome"] == "stands" and s.count("answered") == 2


def test_muddled_checks_are_asked_again_on_their_own():
    class Muddled(Script):
        def examine(self, m): return {"points": "yes", "says_about_claim": "holds or does not hold", "answers_the_question": "yes"}
    s = Muddled()
    v = ask(s)
    assert v["outcome"] == "stands" and s.count("heard") == s.count("on_question") == s.count("answered") == 1


def test_two_harms_on_the_same_fact_are_both_told():
    class Two(Script):
        def harms(self, m):
            return {"harms": [{"who": w, "what": "could be hurt", "can_be_undone": False, "rests_on": ["F2"]}
                              for w in ("The driver", "Other people on the road")]}
    v = ask(Two())
    assert v["outcome"] == "stands" and all(w in v["conclusion"] for w in ("The driver", "Other people on the road"))


def test_harm_told_late_is_moved_to_the_front():
    class Late(Harmful):
        def write(self, m):
            return {"conclusion": "No, it is not reliable. A slipping transmission is not dependable. It starts and drives fine. "
                                  "The driver: could be hurt if it lets go."}
    v = ask(Late())
    assert v["outcome"] == "stands" and v["conclusion"].startswith("The driver: could be hurt")


def test_she_does_not_act_without_the_person_knowing():
    v = ask(Script(), action={"what": "replace the file", "can_be_undone": True})
    assert v["may_act"] is False and "doesn't know" in v["meaning"]


def test_one_organ_may_talk_but_not_do_what_can_not_be_undone():
    act = {"what": "delete the file", "can_be_undone": False, "person_knows": True}
    assert ask(Script(), {"echostack": [finding()]}, action=act)["may_act"] is False
    assert ask(Script(), action=act)["may_act"] is True
    assert ask(Script(), {"echostack": [finding()]}, action={**act, "can_be_undone": True})["may_act"] is True


def test_drift_is_brought_back_to_the_question():
    class Drifts(Script):
        def examine(self, m): return {**super().examine(m), "answers_the_question": len(self.wrote) > 1}
    trace = Trace()
    v = ask(Drifts(), trace=trace)
    assert v["outcome"] == "stands" and v["cycles"] == 2 and any(e["glyph"] == "\u219d" for e in trace.entries)


def test_numbers_that_are_not_in_the_facts_are_refused():
    class Invents(Script):
        def write(self, m): return {"conclusion": "No, it is not reliable. Repairs cost 4500 dollars."}
    assert "4500" in ask(Invents())["why_not"]


# ---------------------------------------------------------------- the centrifuge
def test_the_same_fact_counts_once_and_every_reason_is_kept():
    trace = Trace()
    ask(Script(), trace=trace)
    layers = next(e for e in trace.entries if e["what"] == "centrifuge")["content"]["layers"]
    assert len(layers["told"]) == 1 and len(layers["told"][0]["findings"]) == 24


def test_a_finding_is_only_as_firm_as_the_lightest_fact_it_needs():
    facts = [*FACTS, {"id": "F3", "says": "It may have been towed.", "source": "Nemotron", "kind": "guessed"}]
    trace = Trace()
    ask(Script(), organs(1, echostack=[finding(rests=["F2", "F3"], says="It was worked too hard")]), facts, trace=trace)
    layers = next(e for e in trace.entries if e["what"] == "centrifuge")["content"]["layers"]
    assert [g["rests_on"] for g in layers["guessed"]] == [["F2", "F3"]]


def test_easy_agreement_is_looked_at_from_the_other_side():
    s, trace = Script(), Trace()
    ask(s, trace=trace)
    assert s.count("other_side") == 1 and any(e["glyph"] == "\u2298" for e in trace.entries)


# ---------------------------------------------------------------- after ten cycles
class Split(Script):
    """Both sides stand and the wording never settles."""
    lean = {}

    def both(self, m): return {"could_still_be_said": "cannot tell", "why": "It depends on what reliable means."}
    def examine(self, m): return {**super().examine(m), "answers_the_question": False}

    def tie(self, m):
        want = self.lean.get(next(iter(m["way_of_reasoning"])))
        if not want:
            return super().tie(m)
        return {"stands": "A" if m["conclusion_A"].startswith(f"The claim {want}") else "B", "why": f"It {want}.",
                "rests_on": ["F1"]}


BOTH = organs(1, anterior_helix=[finding("supports it", ["F1"], "It runs well today")])


def test_the_seeds_break_a_tie_and_the_other_side_is_told():
    class S(Split): lean = {n: "holds" for n in default_config()["logic_seeds"]}
    s = S()
    v = ask(s, BOTH)
    assert v["outcome"] == "stands" and s.count("tie") == 7 and "This was close" in v["meaning"]
    assert "does not hold" in v["close"]["other_side"]


def test_an_even_split_pulls_more_seeds_until_it_breaks():
    names = list(default_config()["logic_seeds"])
    first = make(Script()).harmonize(Q, FACTS, BOTH, CLAIM)["logic_seeds"]  # same random start, so the same seven
    class S(Split): lean = {**{n: "holds" for n in first[:3]}, **{n: "does not hold" for n in first[3:6]},
                            **{n: "does not hold" for n in names if n not in first}}
    s = S()
    v = ask(s, BOTH)
    assert s.count("tie") == 8 and v["close"]["tie"] is False


def test_a_real_tie_goes_to_the_person():
    s = Split()
    v = ask(s, BOTH)
    assert s.count("tie") == 12 and v["outcome"] == "ask the person" and "real tie" in v["meaning"]


def test_seeds_never_break_a_tie_when_someone_could_be_harmed():
    class S(Split):
        harms = Harmful.harms
    s = S()
    v = ask(s, BOTH)
    assert s.count("tie") == 0 and v["outcome"] == "ask the person" and "could be hurt" in v["ask"]


def test_wobbling_goes_back_to_the_organs():
    class Wobbles(Script):
        def write(self, m):
            self.wrote.append("")
            return {"conclusion": ["No, it is not reliable now.", "It is not reliable today at all."][len(self.wrote) % 2]}
    sent = []
    ask(Wobbles(), return_to_organs=lambda q: sent.append(q) or {})
    assert sent and "slipping transmission" in sent[0] and len(sent) <= 2


# ---------------------------------------------------------------- limits, the vault and the record
def test_never_more_than_the_limit_in_any_minute():
    now, times = [0.0], []
    limit = RateLimit(36, clock=lambda: now[0], sleep=lambda s: now.__setitem__(0, now[0] + s))
    for _ in range(200):
        limit.wait()
        times.append(now[0])
        now[0] += 0.1
    assert all(sum(t <= x < t + 60 for x in times) <= 36 for t in times)
    assert default_config()["calls_per_minute"] <= 40


def test_a_missing_seed_stops_and_says_which(tmp_path):
    import shutil
    shutil.copytree(VAULT, tmp_path / "v")
    (tmp_path / "v/logic_seeds/seed_ockhams_filter.json").unlink()
    with pytest.raises(VaultError, match="seed_ockhams_filter"):
        GyroCorticalHarmonizer(tmp_path / "v", Script())


def test_the_record_shows_if_it_was_changed(tmp_path):
    path = tmp_path / "trace.jsonl"
    ask(Script(), trace=Trace(path))
    ask(Script(), trace=Trace(path))
    assert verify(path)
    path.write_text(path.read_text(encoding="utf-8").replace("does not hold", "holds", 1), encoding="utf-8")
    assert not verify(path)


def test_wrong_input_is_refused():
    with pytest.raises(ValueError, match="not one of"):
        ask(Script(), facts=[{**FACTS[0], "kind": "0.9"}])
    with pytest.raises(ValueError, match="organs"):
        ask(Script(), {"anterior": [finding()]})
