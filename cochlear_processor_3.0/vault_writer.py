"""
vault_writer.py - append-only record of everything Caleon heard.

One JSON line per event. Records are only ever added. Each one names the record
before it and carries a SHA-256 of itself, so a changed line can be found.

This keeps the hearing record safe on its own. It can be pointed at AIMS or the
Vault System later by passing a different writer to CochlearProcessorV3.
"""
from __future__ import annotations

import hashlib
import json
import os
import threading
import time
from pathlib import Path
from typing import Dict, List, Optional

DEFAULT_PATH = os.path.join("logs", "hearing_vault.jsonl")


def _digest(record: Dict) -> str:
    body = {k: v for k, v in record.items() if k != "record_hash"}
    return hashlib.sha256(json.dumps(body, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()


class HearingVault:
    def __init__(self, path: Optional[str] = None):
        self.path = Path(path or os.environ.get("COCHLEAR_VAULT_PATH", DEFAULT_PATH))
        self._lock = threading.Lock()
        records = self.read()
        self.last_trace_id = records[-1]["trace_id"] if records else None
        self.last_hash = records[-1]["record_hash"] if records else None

    def read(self) -> List[Dict]:
        if not self.path.exists():
            return []
        with self.path.open(encoding="utf-8") as f:
            return [json.loads(line) for line in f if line.strip()]

    def write(self, trace: Dict) -> Dict:
        with self._lock:
            record = json.loads(json.dumps(trace, ensure_ascii=False))
            record["prev_trace_id"] = self.last_trace_id
            record["prev_record_hash"] = self.last_hash
            record["written_at"] = time.time()
            record["record_hash"] = _digest(record)
            self.path.parent.mkdir(parents=True, exist_ok=True)
            with self.path.open("a", encoding="utf-8") as f:
                f.write(json.dumps(record, ensure_ascii=False) + "\n")
                f.flush()
                os.fsync(f.fileno())
            self.last_trace_id, self.last_hash = record["trace_id"], record["record_hash"]
            return record

    def verify(self) -> List[int]:
        """Line numbers that were changed, or whose link to the line before is broken."""
        bad, previous = [], None
        for number, record in enumerate(self.read(), 1):
            if _digest(record) != record.get("record_hash") or record.get("prev_record_hash") != previous:
                bad.append(number)
            previous = record.get("record_hash")
        return bad
