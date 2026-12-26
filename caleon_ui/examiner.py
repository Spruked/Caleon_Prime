"""The seed examination every cognitive organ runs: one Core Four SKG and four logic seeds per pull.

Each of the four organs makes five cycles, up to ten while something can still be worked out. Each cycle starts
from what the earlier ones found, and follows the rules written in the SKGs themselves (their `shared` section).
Findings are handed to the Gyro-Cortical Harmonizer (gyro_cortical_harmonizer_module) in the form it reads.

The design is Core_Four_SKG___Executive_Summary (25 December 2026, v2.0) in Orb_Vault_Template.

The reading is done by Nemotron, because reading meaning takes a language model. What it returns is its
suggestion, and is marked that way in the trace. Its ratings decide nothing and are not asked for.
"""
import json
import logging
import random
import re
import time
from pathlib import Path

VAULT = Path(__file__).resolve().parent.parent / "Orb_Vault_Template"
SKG_DIR = VAULT / "core_four_skgs"
SEED_DIR = VAULT / "master_seed_vault" / "logic_seeds"
REFERENCE_DIR = VAULT / "master_seed_vault" / "refernence_only_seed"
# the Reference Vault: open to every organ on request, never one of the random places
REFERENCES = {**{n: f"vault_{n}_reference.json" for n in ("physics", "biology", "geo", "history", "math", "psych")},
              "physical_constants": "SeedVault-Physics-Constants-1.1.0.json",
              "measurement_units": "SeedVault-Units-Measurement-1.0.0.json"}
PHILOSOPHERS = ("kant", "locke", "hume", "spinoza")
ORGANS = ("anterior_helix", "posterior_helix", "echostack", "echoripple")
READ_BY = "language model suggestion"


def _read(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def load_vault():
    """Every SKG and seed, or an exception: a missing or broken one means no answer."""
    seeds = {p.stem.removeprefix("seed_"): _read(p) for p in sorted(SEED_DIR.glob("seed_*.json"))}
    seeds.pop("gladwell", None)  # advises in the Harmonizer; not in the random pull
    if len(seeds) < 7:
        raise RuntimeError(f"logic seeds not found in {SEED_DIR}")
    return {"philosophers": {p: _read(SKG_DIR / f"caleon_skg_{p}_v1.3.json") for p in PHILOSOPHERS},
            "logics": seeds}


def brief_seed(seed):
    """The part of a seed that says how to reason: its description and terms."""
    entries = seed.get("entries") or seed.get("core_concepts") or []
    return {"description": seed.get("description", ""),
            "terms": [f"{e.get('term', '')}: {e.get('definition', '')}" for e in entries if isinstance(e, dict)],
            **{k: seed[k] for k in ("logic_framework", "operations") if k in seed and not entries}}


def brief_skg(skg, detail=True):
    keys = ("philosopher", "job", "always_asks", "manner", "believes", "leaves_to_others")
    out = {k: skg[k] for k in keys}
    wanted = ("id", "name", "question", "use_when") + (("needs", "steps", "can_find") if detail else ())
    out["examinations"] = [{k: e[k] for k in wanted if k in e} for e in skg["examinations"]]
    if detail:
        out["ways_to_improve_a_conclusion"] = skg["ways_to_improve_a_conclusion"]
        out["where_he_can_go_wrong"] = skg["where_he_can_go_wrong"]
    return out


def as_json(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def parse(text):
    return json.loads(re.search(r"\{.*\}", text, re.S).group(0))


EXAMINE = (
    "You are carrying out one examination inside Caleon. Below are one philosopher and four logic seeds. The seeds "
    "give the method of reasoning; the philosopher gives what is being asked and why it matters. Read the claim and "
    "the evidence for what they mean. Follow these rules:\n{rules}\n\nPHILOSOPHER:\n{skg}\n\nLOGIC SEEDS:\n{seeds}"
    " What is being examined is the claim in the matter. rests_on lists ids from the matter's facts, such as "
    '["F1"]; use no other ids. effect is what the finding does to the claim. harm is null unless someone could suffer '
    "something. If the matter has sent_back_with, answer that exact question."
    '\n\nReply with one JSON object only: {{"findings":[{{"examination":"id","finding":"plain words","why":"the '
    'reasoning","rests_on":["F1"],"kind":"seen|checked|told|figured out|guessed","effect":"supports it|narrows it|'
    'goes against it|must be told|stop until answered|must ask|supports waiting|no objection","harm":{{"who":"",'
    '"what":"","can_be_undone":false}},"better_conclusion":""}}],"changed":"what changed since the last cycle, or nothing",'
    '"still_open":{{"next":"think_deeper|learn_more|ask|leave_open|settled","what":""}},"look_up":""}}. To consult '
    "the Reference Vault set look_up to one of the reference_vaults named in the task, and it arrives next cycle. "
    "Give at least one finding; "
    "'I looked and found no problem' is a finding."
)
class Reader:
    def __init__(self, llm, pause=time.sleep):
        self.llm, self.pause = llm, pause

    def _ask(self, system, user, check):
        """Retries a busy service or a badly shaped reply, then raises."""
        for attempt in range(1, 5):
            try:
                raw, _ = self.llm.chat([{"role": "system", "content": system}, {"role": "user", "content": user}])
                return check(parse(raw))
            except Exception as error:
                if attempt == 4:
                    raise
                logging.getLogger("caleon").warning("Examination retry %d: %s", attempt, str(error)[:200])
                self.pause(20 * attempt if "429" in str(error) else 2)

    def examine(self, organ, pull, matter, earlier):
        skg = pull["skg"]
        rules = skg["shared"]["how_to_use"] + skg["shared"]["each_cycle"] + skg["shared"]["rules"]
        system = EXAMINE.format(rules="\n".join(f"- {r}" for r in rules), skg=as_json(brief_skg(skg)),
                                seeds=as_json({n: brief_seed(s) for n, s in pull["seeds"].items()}))
        task = {"matter": matter, "cycle": len(earlier) + 1, "reference_vaults": list(REFERENCES),
                "earlier_cycles": [{k: c[k] for k in ("cycle", "philosopher", "findings", "still_open")}
                                   for c in earlier[-3:]]}
        wanted = str(earlier[-1].get("look_up", "")) if earlier else ""
        if wanted in REFERENCES:
            task["reference"] = {wanted: (REFERENCE_DIR / REFERENCES[wanted]).read_text(encoding="utf-8-sig")[:12000]}
        if earlier:
            task["go_deeper"] = skg["go_deeper"][(len(earlier) - 1) % len(skg["go_deeper"])]

        def check(found):
            findings = [f for f in found["findings"]
                        if str(f.get("finding", "")).strip() and str(f.get("why", "")).strip()]
            if not findings:  # silence is not approval
                raise ValueError("no finding with a reason")
            still = found.get("still_open") or {}
            return {"findings": findings, "changed": found.get("changed", ""), "look_up": found.get("look_up", ""),
                    "still_open": {"next": still.get("next", "settled"), "what": still.get("what", "")}}

        return self._ask(system, as_json(task), check)

def examine(organ, vault, matter, reader, rng=random):
    cycles, limit = [], 5
    while len(cycles) < limit:
        philosopher = rng.choice(PHILOSOPHERS)
        logics = rng.sample(sorted(vault["logics"]), 4)
        pull = {"philosopher": philosopher, "logics": logics, "skg": vault["philosophers"][philosopher],
                "seeds": {n: vault["logics"][n] for n in logics}}
        found = reader.examine(organ, pull, matter, [dict(c) for c in cycles])
        cycles.append({"cycle": len(cycles) + 1, "organ": organ, "philosopher": philosopher, "logics": logics,
                       "read_by": READ_BY, **found})
        if len(cycles) == 5 and found["still_open"]["next"] == "think_deeper":
            limit = 10
        elif len(cycles) > 5 and found["still_open"]["next"] != "think_deeper":
            break
    return {"cycles": cycles, "still_open": cycles[-1]["still_open"]}
