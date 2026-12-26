"""Repeats three questions through Caleon with the real Nemotron and saves every call and its reasoning.

Changes no app code: it watches the calls from outside. Each run starts with an empty memory.
Usage: python tests/repeat_runs.py OUTPUT_FOLDER [--dry]   (--dry uses a fake model, to check this script)
"""
import hashlib, json, shutil, sys, tempfile, threading, time, uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "caleon_ui"))
import examiner, mind as M, pipeline, services  # noqa: E402

QUESTIONS = {
    "A_slipping": "Is this truck reliable? It starts and drives fine but the transmission slips.",
    "B_no_slipping": "Is this truck reliable? It starts and drives fine.",
    "C_mechanic": "Is this truck reliable? The mechanic checked it last week, found no problems, and it drives fine.",
}
TIMES = 5
here = threading.local()


def fingerprint():
    digest = hashlib.sha256()
    folders = ["caleon_ui", "Orb_Vault_Template", "Epistemic_Gravity_Field",
               "gyro_cortical_harmonizer_module", "caleon-immutable-memory-matrix"]
    for folder in folders:
        for path in sorted((ROOT / folder).rglob("*")):
            if path.suffix in (".py", ".json") and "data" not in path.relative_to(ROOT).parts:
                digest.update(path.read_bytes())
    return digest.hexdigest()


class Recorder:
    def __init__(self, llm):
        self.llm, self.calls, self.lock = llm, [], threading.Lock()

    def chat(self, messages):
        system = messages[0]["content"]
        stage = (getattr(here, "organ", None) or
                 ("first_pass" if system == M.FIRST_PASS else
                  "harmonizer" if system.startswith("You are the reconciliation") else
                  "wording" if system == pipeline.SECOND_PASS else "other"))
        call = {"stage": stage, "started": time.time(), "messages": messages}
        try:
            answer, thinking = self.llm.chat(messages)
            call.update(answer=answer, reasoning=thinking)
            return answer, thinking
        except Exception as error:
            call["error"] = f"{type(error).__name__}: {error}"[:500]
            raise
        finally:
            call["seconds"] = round(time.time() - call["started"], 1)
            with self.lock:
                self.calls.append(call)


class Reader(examiner.Reader):
    def examine(self, organ, pull, matter, earlier):
        here.organ = organ
        try:
            return super().examine(organ, pull, matter, earlier)
        finally:
            here.organ = None


class Fake:
    def chat(self, messages):
        system = messages[0]["content"]
        if system == M.FIRST_PASS:
            out = {"hypothesis": "h", "reply": "r", "evidence": [{"claim": "c", "bearing": "for", "source": "person"}]}
        elif system.startswith("You are the reconciliation"):
            out = {"philosophers": {p: "x" for p in examiner.PHILOSOPHERS}, "conclusion": "open", "answer": "a",
                   "hold": False}
        else:
            out = {"findings": [{"finding": "f", "why": "w", "effect": "supports it"}],
                   "still_open": {"next": "settled"}}
        return json.dumps(out), "thought"


def main():
    out = Path(sys.argv[1]).resolve()
    out.mkdir(parents=True, exist_ok=True)
    dry = "--dry" in sys.argv
    start = fingerprint()
    for n in range(1, (1 if dry else TIMES) + 1):
        for name, question in QUESTIONS.items():
            target = out / f"{name}_{n}.json"
            if target.exists():
                continue
            if fingerprint() != start:
                raise SystemExit("code or seed files changed between runs; stopping")
            llm = Recorder(Fake() if dry else services.Nemotron())
            data = Path(tempfile.mkdtemp())
            mind = M.Mind(data, Reader(llm))
            turn = str(uuid.uuid4())
            began = time.time()
            result = pipeline.reply({"turn_id": turn, "transcription": {"corrected": question}}, llm, [], mind)
            ledger = data / "mind" / "immutable-memory" / "caleon-turns.jsonl"
            if ledger.exists():
                shutil.copy(ledger, out / f"{name}_{n}.ledger.jsonl")
            target.write_text(json.dumps({
                "question": question, "run": n, "seconds": round(time.time() - began), "model": services.NVIDIA_MODEL,
                "fingerprint": start, "result": result, "calls": llm.calls}, ensure_ascii=False, indent=1),
                encoding="utf-8")
            print(f"{name} run {n}: {time.time() - began:.0f}s calls={len(llm.calls)} "
                  f"errors={sum('error' in c for c in llm.calls)} "
                  f"conclusion={(result or {}).get('verdict', {}).get('conclusion')}", flush=True)
    print("done", flush=True)


if __name__ == "__main__":
    main()
