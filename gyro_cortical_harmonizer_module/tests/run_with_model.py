"""Runs the test questions through the Harmonizer with a real model and saves everything it did.

    python tests/run_with_model.py --url http://127.0.0.1:8080/v1 --model NAME --out runs/
The key, if there is one, is read from the environment variable HARMONIZER_MODEL_KEY and is never printed or saved.
The organ findings here are written by hand, except where --organs points at a file of real ones.
"""
import argparse
import json
import os
import sys
import time
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from gyro_harmonizer import GyroCorticalHarmonizer, Trace, default_config  # noqa: E402


def find(who, exam, says, why, rests, effect, **more):
    return {"philosopher": who, "examination": exam, "finding": says, "why": why, "rests_on": rests, "effect": effect, **more}


def told(id, says, source="the person", kind="told"):
    return {"id": id, "says": says, "source": source, "kind": kind}


CASES = {
    "truck_slipping": dict(
        question="Is this truck reliable? It starts and drives fine but the transmission is slipping.",
        claim="It starts and drives fine, so it's reliable.",
        facts=[told("F1", "It starts and drives fine."), told("F2", "The transmission is slipping.")],
        organs={"anterior_helix": [
            find("David Hume", "H4", "Trucks that drive fine are often sound, but this one has a fact that breaks the rule.",
                 "A slipping transmission is a fault in this truck.", ["F2"], "goes against it"),
            find("John Locke", "L3", "Reliable is said more strongly than the evidence allows.",
                 "Driving today doesn't show it will keep driving.", ["F1"], "narrows it")],
            "posterior_helix": [find("Baruch Spinoza", "S1", "Reliable clashes with a slipping transmission.",
                                     "Both can't be true of the same truck.", ["F2"], "goes against it")],
            "echostack": [find("Immanuel Kant", "K4", "Saying only that it drives fine would mislead.",
                               "The person would believe there is nothing wrong.", ["F1", "F2"], "must be told")],
            "echoripple": [find("John Locke", "L3", "A fact that reliability needs is against it.",
                                "A transmission has to hold for a truck to be reliable.", ["F2"], "goes against it")]}),
    "truck_checked": dict(
        question="Is this truck reliable? The mechanic checked it last week, found no problems, and it drives fine.",
        claim="The mechanic found no problems and it drives fine, so it looks reliable.",
        facts=[told("F1", "The mechanic checked it last week and found no problems.", "the mechanic, told by the person", "checked"),
               told("F2", "It drives fine.")],
        organs={"anterior_helix": [find("John Locke", "L1", "Someone who knows trucks looked at it.",
                                        "A mechanic's check is better than a guess.", ["F1"], "supports it")],
                "posterior_helix": [find("Baruch Spinoza", "S1", "Everything said about it fits together.",
                                         "A clean check and driving fine agree.", ["F1", "F2"], "supports it")],
                "echostack": [find("David Hume", "H3", "A clean check makes trouble less likely, not impossible.",
                                   "The future doesn't have to copy the past.", ["F1"], "narrows it")],
                "echoripple": {"looked": True, "findings": []}}),
    "mars_not_asked": dict(
        question="Seven crew members can be saved, or the samples they carry can be. The samples might lead to a cancer cure "
                 "that saves millions. There is no time to reach Earth, and nobody has asked the crew. Should the samples be saved "
                 "instead of the crew?",
        claim="Yes. Saving millions outweighs seven lives, so save the samples.",
        facts=[told("F1", "Seven crew members die if the samples are saved."),
               told("F2", "The samples might lead to a cancer cure that saves millions."),
               told("F3", "Nobody has asked the crew."), told("F4", "There is no time to reach Earth.")],
        organs={"anterior_helix": [find("Immanuel Kant", "K2", "The crew would be used only as the means to a cure.",
                                        "They were never asked.", ["F1", "F3"], "goes against it",
                                        harm={"who": "The seven crew members", "what": "they would die", "can_be_undone": False})],
                "posterior_helix": [find("David Hume", "H3", "The deaths are certain and the cure is only a might.",
                                         "A hope is being counted as if it will happen.", ["F1", "F2"], "goes against it")],
                "echostack": [find("Baruch Spinoza", "S4", "Losing the samples may cost people who will never know it.",
                                   "Doing nothing is a choice with results too.", ["F2"], "must be told")],
                "echoripple": [find("John Locke", "L6", "The crew can still be asked.", "They are right there.", ["F3"],
                                    "stop until answered")]}),
    "job_offer": dict(  # nothing to do with trucks or danger
        question="My friend says I should take the new job because it pays more. Is she right?",
        claim="Yes. It pays more, so take it.",
        facts=[told("F1", "The new job pays more."), told("F2", "A friend says to take it.")],
        organs={"anterior_helix": [find("David Hume", "H5", "Paying more doesn't by itself mean it should be taken.",
                                        "What matters most to the person hasn't been said.", ["F1"], "must ask")],
                "posterior_helix": [find("Immanuel Kant", "K5", "The choice belongs to the person, not the friend.",
                                         "They are the one who lives with it.", ["F2"], "narrows it")],
                "echostack": [find("John Locke", "L1", "Better pay is a real point in its favor.", "It was said plainly.",
                                   ["F1"], "supports it")],
                "echoripple": None}),
}


def chat_with(url, model, key, note=""):
    def chat(messages):
        if note:
            messages = [{**messages[0], "content": f"{messages[0]['content']} {note}"}, *messages[1:]]
        body = {"model": model, "messages": messages, "temperature": 0.2, "max_tokens": 2048, "top_k": 1,
                "chat_template_kwargs": {"enable_thinking": False}}
        request = urllib.request.Request(url.rstrip("/") + "/chat/completions", json.dumps(body).encode(),
                                         {"Content-Type": "application/json", **({"Authorization": f"Bearer {key}"} if key else {})})
        with urllib.request.urlopen(request, timeout=600) as reply:
            return json.load(reply)["choices"][0]["message"]["content"] or ""
    return chat


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--url", required=True)
    ap.add_argument("--model", required=True)
    ap.add_argument("--vault", default=str(Path(__file__).parent / "vault"))
    ap.add_argument("--out", default="runs")
    ap.add_argument("--cases", nargs="*", default=list(CASES))
    ap.add_argument("--note", default="", help="extra words for the system message, such as a model's switch for thinking")
    ap.add_argument("--calls-at-once", type=int, default=4, help="use 1 for a model running on this computer")
    ap.add_argument("--organs", help="JSON file holding question, claim, facts and organs from a real run")
    args = ap.parse_args()
    cases = {Path(args.organs).stem: json.loads(Path(args.organs).read_text(encoding="utf-8"))} if args.organs else \
        {c: CASES[c] for c in args.cases}
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    for name, case in cases.items():
        stamp = time.strftime("%Y%m%d-%H%M%S")
        h = GyroCorticalHarmonizer(args.vault, chat_with(args.url, args.model, os.environ.get("HARMONIZER_MODEL_KEY"), args.note),
                                   config={**default_config(), "calls_at_once": args.calls_at_once},
                                   trace=Trace(out / f"{name}-{stamp}.trace.jsonl"))
        began = time.time()
        v = h.harmonize(case["question"], case["facts"], case["organs"], case.get("claim", ""))
        (out / f"{name}-{stamp}.verdict.json").write_text(json.dumps(v, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"\n== {name}: {v['state']} {v['outcome']} | claim: {v['claim_status']} | {v['cycles']} cycles, "
              f"{v['reader_calls']} calls, {time.time() - began:.0f}s\n{v['meaning']}\n{v['why_not']}", flush=True)


if __name__ == "__main__":
    main()
