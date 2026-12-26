"""The unified harness: one turn through Caleon's organs.

Nemotron pass 1 proposes a claim, a draft and the separate pieces of evidence. The field keeps every item apart.
The four cognitive organs then run in parallel and independently (examiner.py), and hand their findings to the
Gyro-Cortical Harmonizer (gyro_cortical_harmonizer_module), which may send a question back to them. The posterior
starts 20 ms after the anterior and EchoRipple 50 ms after EchoStack; no organ waits for another to finish. A
failed organ is passed on as never having reported. The language model never answers in her place.
"""
import importlib
import json
import logging
import random
import re
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import examiner

ROOT = Path(__file__).resolve().parent.parent
for _folder in (ROOT / "Epistemic_Gravity_Field", ROOT / "gyro_cortical_harmonizer_module",
                ROOT / "caleon-immutable-memory-matrix"):
    if str(_folder) not in sys.path:
        sys.path.append(str(_folder))

FIRST_PASS = (
    "You are the first reasoning pass inside Caleon, a spoken companion. Read what the person said, with the "
    "conversation so far. Do not settle the matter yourself: lay out the evidence so it can be examined. Answer with "
    'one JSON object only: {"hypothesis": "the claim being judged, as a short statement, or empty if nothing is '
    'being judged", "reply": "your draft answer, conversational, at most 60 words, no invented facts", "evidence": '
    '[{"claim": "one fact, short", "bearing": "for|against", "source": "person|knowledge", '
    '"kind": "seen|checked|told|figured out|guessed"}]}. Keep every fact as its '
    "own item, with contrary facts included. kind says how the fact is known: seen, checked (someone who knows "
    "looked at it), told, figured out or guessed. Evidence may be an empty list."
)
STAGGER = {"anterior_helix": 0.0, "posterior_helix": 0.020, "echostack": 0.0, "echoripple": 0.050}


def parse_first_pass(text: str) -> dict:
    """Raises if Nemotron did not give a usable draft: that is a failed turn, not something to guess around."""
    found = examiner.parse(text)
    reply = str(found["reply"]).strip()
    if not reply:
        raise ValueError("empty draft")
    return {"reply": reply, "hypothesis": str(found.get("hypothesis", "")).strip().rstrip("."),
            "evidence": list(found["evidence"])}


def words(text):
    return re.findall(r"[a-z0-9']+", text.lower())


class Mind:
    def __init__(self, data_dir: Path, reader=None, rng=random, chat=None, limit=None):
        """chat: messages in, text out, for the Harmonizer. limit: the RateLimit shared by every model call."""
        self.data = data_dir / "mind"
        self.data.mkdir(parents=True, exist_ok=True)
        self.lock = threading.Lock()
        self.reader, self.rng, self.chat, self.limit = reader, rng, chat, limit
        self.organs = None

    def _load(self):
        """Loaded on first use, so a broken organ means no answer rather than no app."""
        if self.organs:
            return self.organs
        field = importlib.import_module("landscape")
        memory = importlib.import_module("memory_matrix")
        self.organs = {
            "field": field, "harmonizer": importlib.import_module("gyro_harmonizer"), "seeds": examiner.load_vault(),
            "vault": memory.ImmutableMemoryMatrix(self.data, matrix_id="caleon-turns", namespace="caleon"),
        }
        return self.organs

    def draft(self, said: str, history: list, llm) -> dict:
        messages = [{"role": "system", "content": FIRST_PASS}, *history, {"role": "user", "content": said}]
        for attempt in (1, 2):  # one retry when the reply is not in the asked-for shape
            raw, reasoning = llm.chat(messages)
            try:
                return {**parse_first_pass(raw), "reasoning": reasoning}
            except (AttributeError, KeyError, TypeError, ValueError):
                if attempt == 2:
                    raise

    @staticmethod
    def _recall(vault, said, hypothesis):
        """Her last verdict on the same question or hypothesis, or None. Only the same words are recognised."""
        for entry in vault.iterate(reverse=True):
            c = entry.content
            if entry.record_type == "verdict" and (
                    words(c.get("said", "")) == words(said)
                    or (hypothesis and words(c.get("hypothesis", "")) == words(hypothesis))):
                return c
        return None

    def judge(self, said: str, draft: dict, turn_id: str) -> dict:
        """Her organs, then the Harmonizer. Returns the verdict."""
        with self.lock:
            organs = self._load()
            vault = organs["vault"]

            def record(stage, content):
                vault.append(stage, json.loads(json.dumps(content, default=str)), {"turn_id": turn_id},
                             writer_id="caleon")

            hypothesis = draft["hypothesis"]
            before = self._recall(vault, said, hypothesis)
            record("input", {"said": said})
            record("nemotron_first_pass", draft)

            field = organs["field"].Landscape()
            for e in draft["evidence"]:
                field.add(e["claim"], e["bearing"], e.get("source", "knowledge"))
            record("epistemic_gravity_field", {"items": field.organized()})
            # memory is shared: evidence met before on this question comes back, even if left out this time
            for e in (before or {}).get("evidence", []):
                field.add(e["claim"], e["bearing"], "memory")
            items = field.organized()
            facts = self._facts(items, draft["evidence"], (before or {}).get("evidence", []))
            claim = hypothesis or draft["reply"]
            matter = {"said": said, "claim": claim, "draft_reply": draft["reply"], "facts": facts,
                      "concluded_before": before and {k: before.get(k) for k in ("conclusion", "meaning")}}
            missing = {}

            def examine_all(matter, label=""):
                """All four organs at once. Returns each one's findings, or None for one that never reported."""
                def organ(name):
                    time.sleep(STAGGER[name])
                    return examiner.examine(name, organs["seeds"], json.loads(json.dumps(matter)), self.reader,
                                            self.rng)

                with ThreadPoolExecutor(max_workers=4) as pool:
                    running = {name: pool.submit(organ, name) for name in examiner.ORGANS}
                    reports = {}
                    for name, job in running.items():
                        try:
                            report = job.result()
                        except Exception as error:  # noted, and never stops the reasoning
                            logging.getLogger("caleon").exception("%s did not report", name)
                            missing[name] = f"{type(error).__name__}: {error}"[:300]
                            record(name + label, {"reported": False, "error": missing[name]})
                            reports[name] = None
                            continue
                        record(name + label, report)
                        reports[name] = [{**found, "cycle": c["cycle"],
                                          "philosopher": organs["seeds"]["philosophers"][c["philosopher"]]["philosopher"]}
                                         for c in report["cycles"] for found in c["findings"]]
                return reports

            package = organs["harmonizer"]
            harmonizer = package.GyroCorticalHarmonizer(
                examiner.VAULT, self.chat, rate_limit=self.limit, rng=self.rng,
                trace=package.Trace(self.data / "harmonizer.jsonl"),
                return_to_organs=lambda question: examine_all({**matter, "sent_back_with": question}, "_again"))
            reports = examine_all(matter)
            found = harmonizer.harmonize(said, facts, reports, claim)
            record("gyro_cortical_harmonizer", found)

            reasoned = found["outcome"] != "could not reason"
            # her own words are kept as they are when something in them must not be lost to rewording
            exact = found["outcome"] != "stands" or bool(found["harms"] or found["cautions"] or found["close"])
            verdict = {"connected": True, "action": found["outcome"], "meaning": found["meaning"],
                       "held": not reasoned, "conclusion": found["claim_status"],
                       "corrected": reasoned and found["meaning"] != draft["reply"], "exact": exact,
                       "missing": sorted(missing)}
            record("verdict", {**verdict, "said": said, "hypothesis": hypothesis,
                               "evidence": [{**item, "kind": fact["kind"]} for item, fact in zip(items, facts)]})
            return verdict

    @staticmethod
    def _facts(items, drafted, remembered):
        """The field's items in the form the Harmonizer reads. A kind that was not given is not assumed upward."""
        kinds = {str(words(str(e.get("claim", "")))): e.get("kind") for e in [*remembered, *drafted]}
        facts = []
        for n, item in enumerate(items, 1):
            kind, person = kinds.get(str(words(item["claim"]))), "person" in item["sources"]
            if kind not in ("seen", "checked", "told", "figured out", "guessed"):
                kind = "told" if person else "guessed"
            source = "the person" if person else "memory" if "memory" in item["sources"] else "language model"
            facts.append({"id": f"F{n}", "says": item["claim"], "source": source, "kind": kind,
                          "bearing": item["bearing"]})
        return facts
