"""Caleon UI: the user page and the admin panel. Local machine only."""
import json
import os
import re
import secrets
import shutil
import subprocess
import sys
import threading
import time
import uuid
from importlib.util import find_spec
from pathlib import Path
from typing import Optional

from fastapi import Depends, FastAPI, Header, HTTPException, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import FileResponse, JSONResponse, Response, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from starlette.middleware.trustedhost import TrustedHostMiddleware

HERE = Path(__file__).resolve().parent
EARS = HERE.parent / "cochlear_processor_3.0"
sys.path.insert(0, str(EARS))
from cochlear_processor_v3 import CochlearProcessorV3  # noqa: E402
from transcribe import WhisperUnavailable  # noqa: E402
from vault_writer import HearingVault  # noqa: E402

import pipeline  # noqa: E402
from examiner import Reader  # noqa: E402
from mind import Mind  # noqa: E402
from gyro_harmonizer import RateLimit  # noqa: E402  (mind puts its folder on the path)
from services import CALEON_VOICE, Limited, Nemotron, ServiceError, VoiceStudio  # noqa: E402

MAX_AUDIO_BYTES = 25 * 1024 * 1024
HEARTBEAT = 10.0  # seconds; browsers give up on a request that stays silent for about five minutes

# Maintained by hand: update a row when that stage is repaired or connected.
STAGES = [
    ("Cochlear Processor 3.0 and Whisper", "connected"),
    ("Epistemic Gravity Field", "keeps each piece of evidence apart"),
    ("Anterior Pituitary Helix", "seed examinations, read by Nemotron"),
    ("Posterior Pituitary Helix", "seed examinations, read by Nemotron"),
    ("EchoStack", "seed examinations, read by Nemotron"),
    ("EchoRipple", "seed examinations, read by Nemotron"),
    ("Gyro-Cortical Harmonizer", "version 2.0, Nemotron reads, its rules decide"),
    ("AIMS and Vault System", "memory matrix only; AIMS not found"),
    ("GlyphTrace and verdict preservation", "every stage recorded in the memory matrix"),
    ("Unified cognitive harness", "connected"),
    ("End-to-end cognitive validation", "not done"),
    ("Dual-pass Nemotron", "connected"),
    ("Final fidelity verification", "limited word check"),
    ("Voice Studio", "connected"),
    ("Adversarial behavioral validation", "not done"),
]


class TextInput(BaseModel):
    text: str = Field(min_length=1, max_length=4000)
    speaker: str = Field(default="me", min_length=1, max_length=64)
    turn: Optional[uuid.UUID] = None


class Answer(BaseModel):
    trace_id: str
    actual: str = Field(min_length=1, max_length=4000)


class Respond(BaseModel):
    trace_id: str


class Speak(BaseModel):
    trace_id: str
    voice: str = Field(default=CALEON_VOICE, min_length=1, max_length=64)


class AttentionWeight(BaseModel):
    name: str
    weight: float = Field(ge=0.1, le=2.0)


def question_span(record):
    """Which words her question is about: (position, length, the other reading or None)."""
    words = [w["text"] for w in record["transcription"]["words"]]
    quoted = re.findall(r'"([^"]*)"', record.get("clarifying_question") or "")
    if quoted:
        for length in range(1, len(words) + 1):
            for start in range(len(words) - length + 1):
                if " ".join(words[start:start + length]).strip(" .,?!") == quoted[0]:
                    return start, length, quoted[1] if len(quoted) > 1 else None
    return 0, len(words), None  # "say it again": the answer replaces the whole transcript


def for_page(record):
    if record.get("needs_clarification"):
        position, length, other = question_span(record)
        words = record["transcription"]["words"][position:position + length]
        record = {**record, "ask": {"heard": " ".join(w["text"] for w in words).strip(" .,?!"), "other": other}}
    return record


def create_app(data_dir: Path, admin_token: str, transcriber=None, llm=None, voice=None) -> FastAPI:
    llm, voice = llm or Nemotron(), voice or VoiceStudio()
    audio_dir = data_dir / "audio"
    audio_dir.mkdir(parents=True, exist_ok=True)
    # Her memory and record live in the UI's data folder; the processor's folder is never written to.
    ears = CochlearProcessorV3(skg_path=str(data_dir / "hearing_memory.json"),
                               vault=HearingVault(str(data_dir / "hearing_vault.jsonl")), transcriber=transcriber)
    limit = RateLimit(36)  # shared by every call to the model; the Harmonizer counts its own on it
    raw, llm = llm, Limited(llm, limit)
    mind = Mind(data_dir, Reader(llm), chat=lambda messages: raw.chat(messages)[0], limit=limit)
    lock = threading.Lock()  # one listener: the memory and the record chain are shared

    app = FastAPI(title="Caleon", docs_url=None, redoc_url=None, openapi_url=None)
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost"])

    @app.middleware("http")
    async def guard(request: Request, call_next):
        # A custom header cannot be sent cross-site without a CORS grant, which we never give.
        if request.method == "POST" and request.headers.get("x-caleon") != "1":
            return JSONResponse({"detail": "missing X-Caleon header"}, status_code=403)
        response = await call_next(request)
        response.headers["Content-Security-Policy"] = "default-src 'self'; img-src 'self' data:; media-src 'self' blob:"
        response.headers["Cache-Control"] = "no-store"
        return response

    def admin(x_admin_token: str = Header(default="")):
        if not secrets.compare_digest(x_admin_token.encode(), admin_token.encode()):
            raise HTTPException(401, "wrong admin password")

    def said_so_far(speaker: str) -> str:
        recent = [r["transcription"]["corrected"] for r in ears.vault.read() if r.get("speaker_id") == speaker]
        return " ".join(recent[-5:])

    @app.get("/")
    def user_page():
        return FileResponse(HERE / "static" / "index.html")

    @app.get("/admin")
    def admin_page():
        return FileResponse(HERE / "static" / "admin.html")

    app.mount("/static", StaticFiles(directory=HERE / "static"), name="static")

    def hear(body: bytes, speaker: str, turn_id: str):
        stem = audio_dir / str(uuid.uuid4())
        raw, wav = stem.with_suffix(".upload"), stem.with_suffix(".wav")
        raw.write_bytes(body)
        keep = False
        try:
            done = subprocess.run(
                ["ffmpeg", "-nostdin", "-v", "error", "-protocol_whitelist", "file",
                 "-i", str(raw), "-ar", "16000", "-ac", "1", str(wav)],
                capture_output=True, timeout=120)
            if done.returncode != 0:
                raise HTTPException(400, "that file is not readable audio")
            with lock:
                context = {"text": said_so_far(speaker)}
                trace = ears.process_audio_human_like(str(wav), context, speaker, turn_id=turn_id)
            keep = True
            return for_page(trace)
        except FileNotFoundError:
            raise HTTPException(503, "FFmpeg is not installed")
        except WhisperUnavailable as exc:
            raise HTTPException(503, str(exc))
        except ImportError as exc:
            raise HTTPException(503, f"speech recognition is not installed ({exc.name})")
        finally:
            raw.unlink(missing_ok=True)
            if not keep:
                wav.unlink(missing_ok=True)

    @app.post("/api/listen")
    async def listen(request: Request, speaker: str = "me", turn: Optional[uuid.UUID] = None):
        body = bytearray()
        async for chunk in request.stream():
            body += chunk
            if len(body) > MAX_AUDIO_BYTES:
                raise HTTPException(413, "recording is larger than 25 MB")
        if not body:
            raise HTTPException(400, "no audio received")
        return await run_in_threadpool(hear, bytes(body), speaker[:64], str(turn or uuid.uuid4()))

    @app.post("/api/text")
    def text(item: TextInput):
        with lock:
            record = ears.vault.write({
                "trace_id": str(uuid.uuid4()), "turn_id": str(item.turn or uuid.uuid4()), "event": "text",
                "timestamp": time.time(), "processor": "text", "speaker_id": item.speaker,
                "transcription": {"original": item.text, "corrected": item.text},
            })
        return record

    @app.post("/api/answer")
    def answer(item: Answer):
        with lock:
            records = ears.vault.read()
            record = next((r for r in records if r["trace_id"] == item.trace_id), None)
            if record is None or not record.get("needs_clarification"):
                raise HTTPException(404, "she has no open question on that record")
            if any(r.get("clarifies") == item.trace_id for r in records):
                raise HTTPException(409, "that question was already answered")
            position, length, _ = question_span(record)
            # Her record is read from the vault, never taken from the browser. A new record is written.
            return for_page(ears.resolve_doubt(record, position, item.actual, length))

    def find(trace_id: str):
        record = next((r for r in ears.vault.read() if r["trace_id"] == trace_id), None)
        if record is None:
            raise HTTPException(404, "no such record")
        return record

    @app.post("/api/respond")
    def respond(item: Respond):
        with lock:
            records = ears.vault.read()
        record = find(item.trace_id)
        if record.get("event") == "response" or not record["transcription"]["corrected"]:
            raise HTTPException(400, "there is nothing to reply to")
        if record.get("needs_clarification"):
            raise HTTPException(409, "she has a question to settle first")
        history = []
        for past in [r for r in records if r.get("event") == "response"
                     and r.get("speaker_id") == record.get("speaker_id")
                     and pipeline.is_verdict(r.get("verdict"))][-4:]:
            history += [{"role": "user", "content": past["input"]}, {"role": "assistant", "content": past["text"]}]

        def answer():
            result = pipeline.reply(record, llm, history, mind)  # slow: the lock is not held
            if result is None:
                return {"answered": False, "message": pipeline.NO_VERDICT}
            with lock:
                saved = ears.vault.write({
                    "trace_id": str(uuid.uuid4()), "turn_id": record.get("turn_id"), "event": "response",
                    "replies_to": record["trace_id"], "timestamp": time.time(), "processor": "harmonizer",
                    "speaker_id": record.get("speaker_id"), "transcription": {"corrected": result["text"]}, **result,
                })
            return {"answered": True, **saved}

        def stream():
            """Spaces while she thinks, then the reply: still one JSON document."""
            done = {}
            worker = threading.Thread(target=lambda: done.update(reply=answer()), daemon=True)
            worker.start()
            while worker.is_alive():
                worker.join(HEARTBEAT)
                yield " "
            yield json.dumps(done["reply"])

        return StreamingResponse(stream(), media_type="application/json")

    @app.get("/api/reasoning")
    def reasoning():
        return {"running": pipeline.is_reasoning()}

    @app.post("/api/speak")
    def speak(item: Speak):
        record = find(item.trace_id)
        # Only her own words are voiced: a Harmonizer verdict, or the question her hearing is asking.
        if record.get("event") == "response":
            verdict = record.get("verdict")
            text = record.get("text") if pipeline.is_verdict(verdict) else None
        else:
            text = record.get("clarifying_question")
        if not text:
            raise HTTPException(400, "there is nothing for her to say on that record")
        try:
            return Response(voice.speak(text, item.voice), media_type="audio/wav")
        except ServiceError as exc:
            raise HTTPException(502, str(exc))

    @app.get("/api/voices")
    def voices():
        try:
            return voice.voices()
        except ServiceError as exc:
            raise HTTPException(502, str(exc))

    @app.get("/api/admin/status", dependencies=[Depends(admin)])
    def status():
        return {
            "stages": [{"order": i, "name": n, "state": s} for i, (n, s) in enumerate(STAGES, 1)],
            "checks": {"Whisper installed": find_spec("whisper") is not None,
                       "FFmpeg installed": shutil.which("ffmpeg") is not None,
                       "cmudict installed": find_spec("cmudict") is not None,
                       "Hearing record unaltered": not ears.vault.verify(),
                       "NVIDIA key set (Nemotron)": llm.ready(), "Voice Studio running": voice.ready()},
            "traces": len(ears.vault.read()),
        }

    @app.get("/api/admin/traces", dependencies=[Depends(admin)])
    def recent(limit: int = 50):
        return ears.vault.read()[-max(1, min(limit, 500)):][::-1]

    @app.get("/api/admin/hearing", dependencies=[Depends(admin)])
    def hearing():
        with lock:
            return {"attention": ears.skg.data["contextual_attention_weights"],
                    "learning": ears.get_learning_summary()}

    @app.post("/api/admin/attention", dependencies=[Depends(admin)])
    def attention(item: AttentionWeight):
        with lock:
            rules = ears.skg.data["contextual_attention_weights"]
            if item.name not in rules:
                raise HTTPException(404, "no such rule")
            rules[item.name]["weight"] = item.weight
            ears.skg._save_skg()
        return {"saved": True}

    return app


if __name__ == "__main__":
    import uvicorn

    token = os.environ.get("CALEON_ADMIN_PASSWORD") or secrets.token_urlsafe(12)
    port = int(os.environ.get("CALEON_PORT", "8420"))
    print(f"\n  Caleon:  http://127.0.0.1:{port}/\n  Admin:   http://127.0.0.1:{port}/admin"
          f"\n  Admin password: {token}\n", flush=True)
    uvicorn.run(create_app(Path(os.environ.get("CALEON_DATA", HERE / "data")), token),
                host="127.0.0.1", port=port)
