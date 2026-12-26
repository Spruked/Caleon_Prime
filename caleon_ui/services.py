"""Nemotron (remote, NVIDIA NIM) and Voice Studio (local). Nothing here is simulated."""
import json
import os
import urllib.error
import urllib.request

NVIDIA_BASE_URL = os.environ.get("NVIDIA_BASE_URL", "https://integrate.api.nvidia.com/v1")
NVIDIA_MODEL = os.environ.get("NVIDIA_MODEL", "nvidia/nemotron-3-nano-omni-30b-a3b-reasoning")
VOICE_URL = os.environ.get("VOICE_STUDIO_BASE_URL", "http://127.0.0.1:3900")
CALEON_VOICE = os.environ.get("CALEON_VOICE", "Bryan Spruk Sample")  # a Voice Studio profile
VOICE_MODEL = os.environ.get("VOICE_STUDIO_MODEL", "voicestudio/omnivoice").split("/")[-1]


class ServiceError(RuntimeError):
    pass


def _call(name, url, payload=None, headers=None, timeout=60) -> bytes:
    data = None if payload is None else json.dumps(payload).encode()
    request = urllib.request.Request(url, data, {"Content-Type": "application/json", **(headers or {})})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return response.read()
    except urllib.error.HTTPError as exc:
        raise ServiceError(f"{name} refused the request ({exc.code}): {exc.read()[:200].decode(errors='replace')}")
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise ServiceError(f"{name} is not reachable: {getattr(exc, 'reason', exc)}")


class Nemotron:
    model = NVIDIA_MODEL

    def ready(self) -> bool:
        return bool(os.environ.get("NVIDIA_API_KEY"))

    def chat(self, messages):
        """Returns (answer, the model's own reasoning)."""
        key = os.environ.get("NVIDIA_API_KEY")
        if not key:
            raise ServiceError("NVIDIA_API_KEY is not set")
        raw = _call("Nemotron", f"{NVIDIA_BASE_URL}/chat/completions",
                    {"model": self.model, "messages": messages, "max_tokens": 4096, "temperature": 0.3},
                    {"Authorization": f"Bearer {key}"}, timeout=180)
        choice = json.loads(raw)["choices"][0]
        answer = (choice["message"].get("content") or "").strip()
        if not answer:
            raise ServiceError(f"Nemotron returned no answer (finish: {choice.get('finish_reason')})")
        return answer, choice["message"].get("reasoning_content") or ""


class Limited:
    """A model whose every call waits its turn on the shared RateLimit."""

    def __init__(self, llm, limit):
        self.llm, self.limit = llm, limit

    def ready(self) -> bool:
        return self.llm.ready()

    def chat(self, messages):
        self.limit.wait()
        return self.llm.chat(messages)


class VoiceStudio:
    def ready(self) -> bool:
        try:
            _call("Voice Studio", f"{VOICE_URL}/health", timeout=3)
            return True
        except ServiceError:
            return False

    def voices(self):
        listed = json.loads(_call("Voice Studio", f"{VOICE_URL}/v1/audio/voices", timeout=45))["voices"]
        profiles = [{"id": v["id"], "name": v["name"]} for v in listed if v.get("type") == "profile"]
        return sorted(profiles, key=lambda v: v["name"] != CALEON_VOICE)  # her voice first

    def speak(self, text: str, voice: str) -> bytes:
        # The first request after Voice Studio starts loads its model, which is slow.
        return _call("Voice Studio", f"{VOICE_URL}/v1/audio/speech",
                     {"model": VOICE_MODEL, "input": text[:4096], "voice": voice, "response_format": "wav"},
                     timeout=400)
