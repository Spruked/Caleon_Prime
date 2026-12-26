"""The wiring, with a stand-in reader: what each organ pulls, finds and passes on. It cannot test how well
anything is reasoned; that depends on the model that reads."""
import json
import random
import sys
import threading
from pathlib import Path

import pytest

import examiner
import mind as M

sys.path.append(str(Path(M.ROOT) / "gyro_cortical_harmonizer_module" / "tests"))
from test_harmonizer import Script  # noqa: E402  the Harmonizer's own scripted stand-in
from gyro_harmonizer import RateLimit  # noqa: E402

Q = "Is the truck reliable?"


def ev(claim, bearing):
    return {"claim": claim, "bearing": bearing, "source": "person"}


SERVICED = ev("it was serviced on schedule", "for")
SLIPS = ev("the transmission slips", "against")


def draft(evidence):
    return {"hypothesis": "the truck is reliable", "reply": "Yes, it is reliable.", "evidence": evidence}


class Reader:
    """Stands in for the model in the organs. One organ can be told to find a problem."""

    def __init__(self, raises=None, together=None, still="settled"):
        self.raises, self.together, self.still = raises, together, still
        self.pulls = []

    def examine(self, organ, pull, matter, earlier):
        self.pulls.append((organ, pull, matter, earlier))
        if self.together and not earlier and "sent_back_with" not in matter:
            self.together.wait()
        problem = organ == self.raises
        return {"findings": [{"finding": f"{organ} found a fault" if problem else "it was serviced", "why": "because",
                              "examination": "X1", "rests_on": ["F1"],
                              "effect": "goes against it" if problem else "supports it"}],
                "changed": "", "still_open": {"next": self.still, "what": ""}}


@pytest.fixture
def make(tmp_path):
    count = [0]

    def build(reader=None):
        count[0] += 1
        return M.Mind(tmp_path / str(count[0]), reader or Reader(), rng=random.Random(count[0]), chat=Script(),
                      limit=RateLimit(10 ** 6))
    return build


def ask(mind, evidence=(SERVICED,), said=Q):
    return mind.judge(said, draft(list(evidence)), "turn")


def recorded(mind, stage):
    return [e.content for e in mind.organs["vault"].iterate() if e.record_type == stage]


def test_the_vault_has_the_four_skgs_and_the_logic_seeds():
    vault = examiner.load_vault()
    assert set(vault["philosophers"]) == set(examiner.PHILOSOPHERS)
    assert len(vault["logics"]) == 12 and not {"taleb", "gladwell"} & set(vault["logics"])
    for skg in vault["philosophers"].values():
        assert examiner.brief_skg(skg)["examinations"]


def test_each_organ_pulls_one_philosopher_and_four_seeds_for_five_cycles(make):
    mind = make()
    ask(mind)
    for organ in examiner.ORGANS:
        cycles = recorded(mind, organ)[0]["cycles"]
        assert len(cycles) == 5 and all(c["read_by"] == examiner.READ_BY and c["findings"] for c in cycles)
    for organ, pull, _, earlier in mind.reader.pulls:
            assert pull["skg"]["philosopher"] and len(set(pull["logics"])) == 4 and len(earlier) < 5


def test_the_harmonizer_hears_all_four_philosophers_and_organs(make):
    mind = make()
    ask(mind)
    found = recorded(mind, "gyro_cortical_harmonizer")[0]
    assert set(found["philosophers_heard"]) == set(examiner.PHILOSOPHERS) and len(found["logic_seeds"]) == 7
    assert set(found["organs"]) == set(examiner.ORGANS) and all(s == "cleared" for s in found["organs"].values())


def test_every_philosopher_and_seed_is_open_to_every_organ():
    vault, rng = examiner.load_vault(), random.Random(1)
    for organ in examiner.ORGANS:
        cycles = [c for _ in range(60) for c in examiner.examine(organ, vault, {}, Reader(), rng)["cycles"]]
        assert {c["philosopher"] for c in cycles} == set(examiner.PHILOSOPHERS)
        assert {n for c in cycles for n in c["logics"]} == set(vault["logics"])


def test_the_four_organs_run_at_the_same_time(make):
    together = threading.Barrier(4, timeout=20)  # breaks if any organ waits for another to finish
    assert ask(make(Reader(together=together)))["conclusion"] == "holds"


@pytest.mark.parametrize("organ", examiner.ORGANS)
def test_what_each_organ_finds_can_change_her_answer(make, organ):
    plain = ask(make())["meaning"]
    verdict = ask(make(Reader(raises=organ)))
    assert verdict["meaning"] != plain and f"{organ} found a fault" in verdict["meaning"] and verdict["corrected"]


def test_an_open_conflict_goes_on_to_ten_cycles(make):
    mind = make(Reader(still="think_deeper"))
    ask(mind)
    assert all(len(recorded(mind, organ)[0]["cycles"]) == 10 for organ in examiner.ORGANS)


def test_every_piece_of_evidence_stays_distinct_and_memory_brings_it_back(make):
    mind = make()
    ask(mind, [SERVICED, SLIPS])
    kept = recorded(mind, "epistemic_gravity_field")[0]["items"]
    assert [i["claim"] for i in kept] == [SERVICED["claim"], SLIPS["claim"]] and kept[1]["opposes"] == ["e1"]
    ask(mind, [SERVICED])
    later = mind.reader.pulls[-1][2]["facts"]
    assert [i["source"] for i in later if i["says"] == SLIPS["claim"]] == ["memory"]


class Model:
    def __init__(self, *replies):
        self.replies, self.calls = list(replies), 0

    def chat(self, messages):
        self.calls += 1
        return (self.replies[min(self.calls, len(self.replies)) - 1], "")


def pull_one():
    vault = examiner.load_vault()
    return {"skg": vault["philosophers"]["hume"], "seeds": {n: vault["logics"][n] for n in ("logic", "apriori")}}


def test_an_empty_or_unreasoned_finding_is_not_accepted():
    model = Model('{"findings": []}', '{"findings": [{"finding": "fine"}]}', "not json")
    with pytest.raises(Exception):
        examiner.Reader(model, pause=lambda s: None).examine("echostack", pull_one(), {}, [])
    assert model.calls == 4


def test_the_reader_is_sent_the_skg_and_the_seeds():
    good = {"findings": [{"finding": "ok", "why": "because"}], "still_open": {"next": "settled"}}
    model = Model(json.dumps(good))
    seen = []
    model.chat, chat = lambda m: (seen.append(m), chat(m))[1], model.chat
    examiner.Reader(model).examine("echostack", pull_one(), {"said": "x"}, [])
    assert "David Hume" in seen[0][0]["content"] and "Are we sure, or just used to it?" in seen[0][0]["content"]
    assert "apriori" in seen[0][0]["content"]


class Broken(Reader):
    def __init__(self, *broken):
        super().__init__()
        self.broken = broken

    def examine(self, organ, pull, matter, earlier):
        if organ in self.broken:
            raise RuntimeError("organ down")
        return super().examine(organ, pull, matter, earlier)


def test_a_missing_organ_is_noted_and_does_not_stop_her(make):
    mind = make(Broken("echostack"))
    verdict = ask(mind)
    assert "3 sides instead of 4" in verdict["meaning"] and "echostack never reported" in verdict["meaning"]
    assert recorded(mind, "echostack")[0]["reported"] is False


def test_with_one_organ_she_says_to_check_it(make):
    assert "from one side" in ask(make(Broken(*examiner.ORGANS[1:])))["meaning"]


def test_with_no_organ_the_model_does_not_answer_for_her(make):
    verdict = ask(make(Broken(*examiner.ORGANS)))
    assert verdict["meaning"] == "I couldn't reason this one through." and verdict["held"]


def test_an_organ_can_consult_the_reference_vault():
    good = {"findings": [{"finding": "ok", "why": "because"}]}
    model, seen = Model(json.dumps(good)), []
    real = model.chat
    model.chat = lambda m: (seen.append(json.loads(m[1]["content"])), real(m))[1]
    examiner.Reader(model).examine("echostack", pull_one(), {}, [
        {"cycle": 1, "philosopher": "hume", "findings": [], "still_open": {}, "look_up": "physics"}])
    assert seen[0]["reference"]["physics"] and "measurement_units" in seen[0]["reference_vaults"]
