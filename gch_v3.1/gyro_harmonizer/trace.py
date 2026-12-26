"""The record. Every step is added in order and nothing is changed afterwards."""
import hashlib
import json
import threading
import time
from pathlib import Path


class Trace:
    def __init__(self, path=None, sink=None):
        """path: a file to add to. sink: a function that also gets each entry, such as GlyphTrace."""
        self.path, self.sink = Path(path) if path else None, sink
        self.entries, self.lock, self.last = [], threading.Lock(), "start"
        if self.path and self.path.exists():
            lines = [x for x in self.path.read_text(encoding="utf-8").splitlines() if x.strip()]
            if lines:
                self.last = json.loads(lines[-1])["hash"]

    def add(self, what: str, content: dict, glyph: str = ""):
        with self.lock:
            entry = {"at": time.time(), "what": what, "glyph": glyph,
                     "content": json.loads(json.dumps(content, default=str)), "before": self.last}
            entry["hash"] = self.fingerprint(entry)
            self.last = entry["hash"]
            self.entries.append(entry)
            if self.path:
                self.path.parent.mkdir(parents=True, exist_ok=True)
                with open(self.path, "a", encoding="utf-8") as f:
                    f.write(json.dumps(entry, ensure_ascii=False) + "\n")
            if self.sink:
                self.sink(entry)

    @staticmethod
    def fingerprint(entry: dict) -> str:
        body = {k: v for k, v in entry.items() if k != "hash"}
        return hashlib.sha256(json.dumps(body, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def glyph_sink(glyph_trace):
    """Trace(sink=glyph_sink(GlyphTrace())): every step is also recorded as a glyph, under its own hash."""
    return lambda entry: glyph_trace.record_glyph(entry["hash"], {k: v for k, v in entry.items() if k != "hash"})


def verify(path) -> bool:
    """True if no entry in the file was changed, removed from the middle or reordered."""
    before = "start"
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        if line.strip():
            entry = json.loads(line)
            if entry["before"] != before or Trace.fingerprint(entry) != entry["hash"]:
                return False
            before = entry["hash"]
    return True
