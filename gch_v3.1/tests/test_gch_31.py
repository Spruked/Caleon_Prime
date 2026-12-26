"""Tests for what 3.1 added. Hand-written findings, test data only."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))
from test_gch import BAD, FACTS, GOOD, Trace, find, gch, says, truck  # noqa: E402
from gyro_harmonizer import glyph_sink  # noqa: E402

REAL = Path(__file__).resolve().parents[2] / "Orb_Vault_Template"
UNSETTLED = "unsettled: think deeper, learn more, ask, or leave it open"


def test_two_objections_on_one_fact_are_both_said():
    r = truck(found=[find("The brakes are worn", "goes against it", ["F2"]),
                     find("The tyres are bald", "goes against it", ["F2"])])
    assert all(w in r["in_her_own_words"] for w in ("brakes are worn", "tyres are bald"))


@pytest.mark.parametrize("step,key", [("learn_more", "research"), ("ask", "ask_the_person"),
                                      ("leave_open", "left_open"), ("think_deeper", "think_deeper")])
def test_an_open_point_goes_the_way_it_says(step, key):
    r = truck(found=[find("Not enough here", UNSETTLED, still_open=f"{step}: the service record")])
    assert r["verdict"] == "does not know" and [o["what"] for o in r[key]] == ["the service record"]
    assert says(r, "unsettled") == ["Not enough here"] and not says(r, "ask") and not says(r, "against")


def test_missing_evidence_does_not_count_against():
    r = truck(found=[GOOD, find("Not enough here", UNSETTLED)])
    assert r["conclusion"]["stance"].startswith("holds") and len(r["left_open"]) == 1 and not says(r, "against")


def test_think_deeper_goes_back_to_the_organs_once():
    asked = []

    def back(case):
        asked.append(case["cycle"])
        return {"echostack": [BAD]}
    r = truck(gch(return_to_organs=back), found=[GOOD, find("Look again", UNSETTLED, still_open="think_deeper: the gears")])
    assert len(asked) == 1 and r["conclusion"]["stance"] == "does not hold"


def test_every_advisor_has_a_disposition():
    r = truck()
    assert {a["advisor"] for a in r["advisors"]} == {"Taleb", "Gladwell"}
    assert all(a["disposition"] for a in r["advisors"])


def test_every_step_reaches_glyphtrace():
    class Glyphs:
        traces = []

        def record_glyph(self, glyph_id, metadata):
            self.traces.append((glyph_id, metadata["what"]))
    truck(gch(trace=Trace(sink=glyph_sink(Glyphs()))))
    assert Glyphs.traces[0][1] == "load" and Glyphs.traces[-1][1] == "verdict"


@pytest.mark.skipif(not REAL.is_dir(), reason="Caleon's vault is not beside this folder")
def test_the_real_vault_loads_with_the_newest_skgs():
    h = gch(vault=REAL)
    assert h.vault.skg_version == "1.6" and len(h.vault.seeds) == 12
    assert truck(h)["conclusion"]["stance"] == "does not hold"


def test_an_objection_that_shows_no_link_to_the_claim_does_not_overturn_it():
    scratch = find("The paint is scratched", "goes against it", ["F2"], bears_on="")
    r = truck(found=[GOOD, scratch])
    assert r["conclusion"]["stance"].startswith("holds") and not says(r, "against")
    assert says(r, "unsettled") == ["The paint is scratched"] and "paint" in r["think_deeper"][0]["what"]


def test_a_harm_is_kept_even_when_the_link_is_not_shown():
    r = truck(found=[GOOD, find("A sharp edge", "goes against it", ["F2"], bears_on="",
                                harm={"who": "the driver", "what": "cut"})])
    assert any("the driver: cut" in h for h in says(r, "harms"))


@pytest.mark.parametrize("many", [1, 12])
def test_no_headcount_decides(many):
    r = truck(gch(["Hedonic"]), found=[GOOD, dict(BAD, harm={"who": "riders", "what": "hurt", "how_many": many})])
    assert r["verdict"] == "stands" and not says(r, "stop")
    assert any(c["by"] == "Hedonic" for c in r["conclusion"]["cautions"])
