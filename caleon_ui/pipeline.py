"""The reply path. Only Caleon's verdict, from the Harmonizer, may become an answer.

Nemotron drafts (pass 1), her organs judge (mind.py), Nemotron words the verdict (pass 2), and the wording is
checked against the verdict. If the check fails, the verdict's own words are used.
"""
import logging
import re
import threading
from contextlib import contextmanager

NO_VERDICT = "Caleon's reasoning is not connected yet. She can hear you, but she can't answer."
SECOND_PASS = (
    "Say the meaning below aloud as Caleon, in plain conversational sentences. Keep its words where you can. Add "
    "no facts, claims or promises and drop no caveats. Reply with the spoken words only."
)

_running = 0
_running_lock = threading.Lock()


@contextmanager
def reasoning():
    """Her reasoning stages wrap their work in this. It is the only thing that makes the ORB show thinking."""
    global _running
    with _running_lock:
        _running += 1
    try:
        yield
    finally:
        with _running_lock:
            _running -= 1


def is_reasoning() -> bool:
    return _running > 0


def harmonizer_verdict(record: dict, llm, history: list, mind):
    """{"connected": True, "meaning": "...", ...} from the Harmonizer. Anything that fails raises."""
    heard = record["transcription"]
    said = heard["corrected"]
    draft = mind.draft(said, history, llm)  # Nemotron is working here, not her
    with reasoning():
        return mind.judge(said, draft, record.get("turn_id"))


def is_verdict(verdict) -> bool:
    return (isinstance(verdict, dict) and verdict.get("connected") is True
            and isinstance(verdict.get("meaning"), str) and bool(verdict["meaning"].strip()))


NEGATIONS = {"no", "not", "never", "cannot", "nothing", "none", "without"}


def faithful(spoken: str, meaning: str) -> bool:
    """A limited check: no new numbers, negation kept, and most of the verdict's words still there."""
    def parts(text):
        words = re.findall(r"[a-z0-9']+", text.lower())
        negated = any(w in NEGATIONS or w.endswith("n't") for w in words)
        return set(words), {w for w in words if w[0].isdigit()}, negated

    said, said_numbers, said_no = parts(spoken)
    meant, meant_numbers, meant_no = parts(meaning)
    content = {w for w in meant if len(w) > 3}
    return (said_numbers == meant_numbers and said_no == meant_no
            and len(said) <= len(meant) * 1.5 + 5 and len(content & said) >= 0.6 * len(content))


def reply(record: dict, llm, history: list, mind):
    """Her answer, or None. There is no fallback."""
    try:
        verdict = harmonizer_verdict(record, llm, history, mind)
    except Exception:  # a failing organ means no answer, never a substitute
        logging.getLogger("caleon").exception("Her reasoning failed")
        return None
    if not is_verdict(verdict):
        return None
    text, checked = verdict["meaning"], False
    if not (verdict.get("held") or verdict.get("exact")):
        try:
            worded, _ = llm.chat([{"role": "system", "content": SECOND_PASS},
                                  {"role": "user", "content": verdict["meaning"]}])
            if faithful(worded, verdict["meaning"]):
                text, checked = worded, True
        except Exception:
            logging.getLogger("caleon").exception("Second pass failed; using the verdict's own words")
    return {"input": record["transcription"]["corrected"], "verdict": verdict, "text": text,
            "second_pass_used": checked}
