import json
import sys
import time
from pathlib import Path

import numpy as np
import pytest

sys.path.append(str(Path(__file__).resolve().parent.parent / "gyro_cortical_harmonizer_module" / "tests"))
import soundfile
from fastapi.testclient import TestClient

import pipeline
import services
from server import create_app  # puts the Harmonizer on the path
from test_harmonizer import Script
from transcribe import Hearing, Word

@pytest.fixture(autouse=True)
def no_waiting(monkeypatch):
    """The stand-in model has no call limit. The real app shares one RateLimit."""
    import server
    real = server.RateLimit
    monkeypatch.setattr(server, "RateLimit", lambda *_: real(10 ** 6))


H = {"X-Caleon": "1"}
A = {"X-Admin-Token": "pw"}


def heard(text, **unsure):
    words = [Word(w, i * 0.3, i * 0.3 + 0.2, unsure.get(w, 0.99)) for i, w in enumerate(text.split())]
    return Hearing(text, words, "en")


class Listener:
    """First call is her human-like ear, second is the untouched recording."""

    def __init__(self):
        self.calls = 0

    def __call__(self, audio, sample_rate):
        self.calls += 1
        return heard("it does not slip") if self.calls % 2 else heard("it does slip", does=0.6)


@pytest.fixture
def client(tmp_path):
    return TestClient(create_app(tmp_path / "data", "pw", Listener()), base_url="http://127.0.0.1")


def wav(tmp_path):
    t = np.arange(16000) / 16000
    soundfile.write(tmp_path / "a.wav", (0.3 * np.sin(2 * np.pi * 300 * t)).astype(np.float32), 16000)
    return (tmp_path / "a.wav").read_bytes()


def listen(client, tmp_path):
    return client.post("/api/listen?speaker=me", headers=H, content=wav(tmp_path)).json()


def test_pages_load(client):
    for path in ("/", "/admin", "/static/user.js", "/static/orb.js", "/static/orb.webp", "/static/admin.js"):
        assert client.get(path).status_code == 200


def test_listen_shows_both_hearings_and_her_question(client, tmp_path):
    reply = listen(client, tmp_path)
    assert reply["transcription"]["original"] == "it does not slip"
    assert reply["transcription"]["corrected"] == "it does slip"
    assert reply["spoken_corrections"] and reply["turn_id"]
    assert 'does not slip' in reply["clarifying_question"] and reply["ask"]["other"]


def test_answer_adds_a_record_and_leaves_the_old_one(client, tmp_path):
    first = listen(client, tmp_path)
    reply = client.post("/api/answer", headers=H, json={"trace_id": first["trace_id"], "actual": first["ask"]["other"]})
    assert reply.status_code == 200
    assert reply.json()["transcription"]["corrected"] == "it does not slip"
    assert reply.json()["clarifies"] == first["trace_id"] and not reply.json()["needs_clarification"]
    newest, oldest = client.get("/api/admin/traces", headers=A).json()
    assert oldest["transcription"]["corrected"] == "it does slip" and newest["clarifies"] == oldest["trace_id"]
    checks = client.get("/api/admin/status", headers=A).json()["checks"]
    assert checks["Hearing record unaltered"]
    again = client.post("/api/answer", headers=H, json={"trace_id": first["trace_id"], "actual": "x"})
    assert again.status_code == 409


def test_text_and_admin(client):
    assert client.post("/api/text", headers=H, json={"text": "hello"}).json()["event"] == "text"
    assert "learning" in client.get("/api/admin/hearing", headers=A).json()
    ok = client.post("/api/admin/attention", headers={**H, **A}, json={"name": "important_keyword", "weight": 1.2})
    assert ok.status_code == 200


def test_bad_audio_is_rejected_and_not_kept(client, tmp_path):
    assert client.post("/api/listen", headers=H, content=b"not audio").status_code == 400
    assert not list((tmp_path / "data" / "audio").iterdir())


def test_access_controls(client):
    assert client.get("/api/admin/status").status_code == 401
    assert client.get("/api/admin/status", headers={"X-Admin-Token": "no"}).status_code == 401
    assert client.post("/api/text", json={"text": "hi"}).status_code == 403
    assert client.get("/", headers={"Host": "evil.example"}).status_code == 400


MARKER = "WORDS-FROM-NEMOTRON"


class LLM:
    model = "fake"

    def __init__(self):
        self.seen = []

    def ready(self):
        return True

    def chat(self, messages):
        self.seen.append(messages)
        return (MARKER, MARKER)


class Voice:
    def __init__(self):
        self.spoken = []

    def ready(self):
        return True

    def voices(self):
        return [{"id": "v1", "name": "One"}]

    def speak(self, text, voice):
        self.spoken.append(text)
        return f"{voice}:{text}".encode()


def switched_off(*_):
    return {"connected": False, "meaning": "text from a switched-off stage"}


def crashing(*_):
    raise RuntimeError("the Harmonizer fell over")


def harness(tmp_path, monkeypatch, organ):
    llm, voice = LLM(), Voice()
    # Also catch anyone who builds their own Nemotron instead of using the one passed in.
    monkeypatch.setattr(services.Nemotron, "chat", lambda self, messages: llm.chat(messages))
    if organ:
        monkeypatch.setattr(pipeline, "harmonizer_verdict", organ)
    app = create_app(tmp_path / "d", "pw", Listener(), llm, voice)
    return TestClient(app, base_url="http://127.0.0.1"), llm, voice


def unloadable(record, llm, history, mind):
    raise ModuleNotFoundError("an organ is missing")


@pytest.mark.parametrize("organ", [unloadable, switched_off, crashing], ids=["missing", "switched-off", "crashing"])
def test_without_her_verdict_nothing_from_nemotron_gets_out(tmp_path, monkeypatch, organ):
    client, llm, voice = harness(tmp_path, monkeypatch, organ)
    typed = client.post("/api/text", headers=H, json={"text": "hello"})
    asked = listen(client, tmp_path)
    settled = client.post("/api/answer", headers=H,
                          json={"trace_id": asked["trace_id"], "actual": "it does slip"}).json()
    for record in (typed.json(), settled):
        reply = client.post("/api/respond", headers=H, json={"trace_id": record["trace_id"]})
        assert reply.status_code == 200
        assert reply.json() == {"answered": False, "message": pipeline.NO_VERDICT}
        assert client.post("/api/speak", headers=H, json={"trace_id": record["trace_id"]}).status_code == 400
    traces = client.get("/api/admin/traces", headers=A).json()
    assert not [r for r in traces if r.get("event") == "response"]
    assert MARKER not in json.dumps([traces, asked, settled]) and not voice.spoken
    # She can still ask her hearing question aloud.
    assert client.post("/api/speak", headers=H, json={"trace_id": asked["trace_id"]}).status_code == 200
    assert voice.spoken == [asked["clarifying_question"]] and not llm.seen


def test_her_verdict_is_given_in_her_own_words(tmp_path, monkeypatch):
    client, llm, voice = harness(tmp_path, monkeypatch, lambda *_: {"connected": True, "meaning": "Her verdict."})
    sent = client.post("/api/text", headers=H, json={"text": "hello"}).json()
    reply = client.post("/api/respond", headers=H, json={"trace_id": sent["trace_id"]}).json()
    assert reply["answered"] and reply["text"] == "Her verdict." and reply["turn_id"] == sent["turn_id"]
    client.post("/api/speak", headers=H, json={"trace_id": reply["trace_id"]})
    # the second pass wandered off (the fake model says something else), so her own words are used
    assert voice.spoken == ["Her verdict."] and len(llm.seen) == 1 and not reply["second_pass_used"]


def test_reasoning_is_reported_only_while_her_stages_run(tmp_path, monkeypatch):
    during = {}

    def ears(audio, sample_rate):
        during["whisper"] = pipeline.is_reasoning()
        return heard("hello")

    def organ(*_):
        with pipeline.reasoning():
            during["her stages"] = pipeline.is_reasoning()
            raise RuntimeError("fell over mid-thought")

    monkeypatch.setattr(pipeline, "harmonizer_verdict", organ)
    client = TestClient(create_app(tmp_path / "d", "pw", ears, LLM(), Voice()), base_url="http://127.0.0.1")
    assert client.get("/api/reasoning").json() == {"running": False}
    sent = listen(client, tmp_path)
    client.post("/api/respond", headers=H, json={"trace_id": sent["trace_id"]})
    assert during == {"whisper": False, "her stages": True}
    assert client.get("/api/reasoning").json() == {"running": False}  # also after a crash


def test_an_old_nemotron_reply_is_not_voiced(tmp_path, monkeypatch):
    from vault_writer import HearingVault

    (tmp_path / "d").mkdir()
    HearingVault(str(tmp_path / "d" / "hearing_vault.jsonl")).write({
        "trace_id": "old", "event": "response", "timestamp": 0.0, "text": MARKER,
        "verdict": {"connected": False, "meaning": MARKER}, "transcription": {"corrected": MARKER}})
    client, _, voice = harness(tmp_path, monkeypatch, None)
    assert client.post("/api/speak", headers=H, json={"trace_id": "old"}).status_code == 400
    assert not voice.spoken


def test_no_reply_while_she_has_a_question(tmp_path):
    llm = LLM()
    client = TestClient(create_app(tmp_path / "d", "pw", Listener(), llm, Voice()), base_url="http://127.0.0.1")
    first = listen(client, tmp_path)
    assert client.post("/api/respond", headers=H, json={"trace_id": first["trace_id"]}).status_code == 409
    assert not llm.seen
    assert client.post("/api/speak", headers=H, json={"trace_id": first["trace_id"]}).status_code == 200


DRAFT = {"hypothesis": "", "reply": "No, it is not safe to run it with 2 bad tyres.",
         "evidence": [{"claim": "two tyres are bad", "bearing": "against", "source": "person"}]}
FINDING = {"findings": [{"finding": "looked", "why": "because", "rests_on": ["F1"], "effect": "goes against it"}], "still_open": {"next": "settled"}}


class Nemotron(LLM):
    """Pass 1 gives a draft, the organs examine, the Harmonizer asks its questions, pass 2 rewords the verdict."""

    def __init__(self, draft=DRAFT, worded=None):
        super().__init__()
        self.draft, self.worded, self.script = draft, worded, Script()

    def chat(self, messages):
        self.seen.append(messages)
        system = messages[0]["content"]
        if "first reasoning pass" in system:
            return (json.dumps(self.draft), "why")
        if "one examination inside" in system:
            return (json.dumps(FINDING), "why")
        if "reading part of Caleon" in system:
            return (self.script(messages), "why")
        verdict = messages[-1]["content"]  # pass 2: say it as given unless the test wants otherwise
        return (self.worded or verdict, "why")


def ask(tmp_path, llm):
    voice = Voice()
    client = TestClient(create_app(tmp_path / "d", "pw", Listener(), llm, voice), base_url="http://127.0.0.1")
    sent = client.post("/api/text", headers=H, json={"text": "Is this truck reliable?"}).json()
    reply = client.post("/api/respond", headers=H, json={"trace_id": sent["trace_id"]}).json()
    client.post("/api/speak", headers=H, json={"trace_id": reply.get("trace_id", "none")})
    return reply, voice, tmp_path / "d" / "mind" / "immutable-memory" / "caleon-turns.jsonl"


def test_a_turn_goes_through_every_organ_in_order(tmp_path):
    reply, voice, ledger = ask(tmp_path, Nemotron())
    assert reply["answered"] and reply["verdict"]["action"] == "stands" and voice.spoken == [reply["text"]]
    stages = [json.loads(line)["record_type"] for line in ledger.read_text(encoding="utf-8").splitlines()]
    assert stages == ["input", "nemotron_first_pass", "epistemic_gravity_field", "anterior_helix", "posterior_helix",
                      "echostack", "echoripple", "gyro_cortical_harmonizer", "verdict"]


def test_the_harmonizers_conclusion_is_spoken_instead_of_the_draft(tmp_path):
    reply, voice, _ = ask(tmp_path, Nemotron())
    assert reply["verdict"]["corrected"] and reply["text"] != DRAFT["reply"] and voice.spoken == [reply["text"]]


def test_a_rewording_that_changes_the_verdict_is_dropped(tmp_path):
    reply, voice, _ = ask(tmp_path, Nemotron(worded="Yes, go ahead."))
    assert not reply["second_pass_used"] and voice.spoken == [reply["verdict"]["meaning"]]


def test_an_unusable_draft_gives_no_answer(tmp_path):
    reply, voice, _ = ask(tmp_path, Nemotron({"reply": "hello"}))
    assert reply == {"answered": False, "message": pipeline.NO_VERDICT} and not voice.spoken


def test_a_slow_answer_keeps_the_browser_connected(tmp_path, monkeypatch):
    import server
    monkeypatch.setattr(server, "HEARTBEAT", 0.05)

    class Slow(Nemotron):
        def chat(self, messages):
            if "first reasoning pass" in messages[0]["content"]:
                time.sleep(0.3)
            return super().chat(messages)

    client = TestClient(create_app(tmp_path / "d", "pw", Listener(), Slow(), Voice()), base_url="http://127.0.0.1")
    sent = client.post("/api/text", headers=H, json={"text": "Is this truck reliable?"}).json()
    reply = client.post("/api/respond", headers=H, json={"trace_id": sent["trace_id"]})
    assert reply.text.startswith("   ") and reply.json()["answered"]
