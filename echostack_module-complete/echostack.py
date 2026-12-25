from __future__ import annotations
import json
import time
from typing import Any, Dict, Optional, List, Callable
from .reflection_logger import EchoReflectVault

class EchoStack:
    """
    EchoStack Module (Core Reasoning Layer)
    Assigned Logics:
    - Nonmonotonic, A Posteriori
    - Spinoza, Hume, Taleb, Proverbs, Ockham
    - Formal Logic (seed.logic.json)
    """

    def __init__(
        self,
        vaults: Optional[Dict[str, Any]] = None,
        harmonizer_cb: Optional[Callable[[Dict[str, Any]], None]] = None
    ):
        self.vaults = vaults or {}
        self.harmonizer_cb = harmonizer_cb
        self.reflection_vault = EchoReflectVault()
        self.logic_registry = {}

        # NEW tracking additions 👇
        self.cycles_run = 0
        self.last_error = None
        self.last_latency = 0
        self.glyph_path = "echostack_module/glyph_trace.json"
        self.telemetry_path = "echostack_module/telemetry.json"

        self._load_seed_logic()

    def _load_seed_logic(self) -> None:
        """
        Load and index formal logic entries from seed_logic vault.
        """
        logic_vault = self.vaults.get("seed_logic")
        if not logic_vault:
            print("[EchoStack] ⚠️ seed_logic vault missing.")
            return

        for entry in logic_vault.get("entries", []):
            logic_id = entry.get("id")
            if logic_id:
                self.logic_registry[logic_id] = entry

        print(f"[EchoStack] ✅ Loaded {len(self.logic_registry)} logic primitives.")

    def run_logic(self, input_expr: str, logic_id: str = "logic:gate_and") -> dict:
        self.cycles_run += 1
        start = time.time()

        logic_def = self.logic_registry.get(logic_id)
        if not logic_def:
            self.last_error = f"Logic ID {logic_id} not found."
            return {"error": self.last_error}

        # Example verdict logic (stubbed, not computed)
        verdict = {
            "symbol": logic_def.get("symbol", "∧"),
            "description": logic_def.get("definition", ""),
            "type": logic_def.get("type"),
            "source": logic_id
        }

        end = time.time()
        self.last_latency = round((end - start) * 1000)

        self.log_glyph_trace({
            "vault_trace_id": f"echo_{logic_id}_0001",
            "symbol": verdict["symbol"],
            "resonance": "stable",
            "drift_score": 0.001,
            "pulse_time": time.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "linked_vaults": ["seed_logic"]
        })

        self.update_telemetry(drift=0.001, recursion_depth=1)
        return verdict

    def log_glyph_trace(self, trace_data: dict):
        with open(self.glyph_path, "a", encoding="utf-8") as f:
            f.write(json.dumps(trace_data) + "\n")

    def update_telemetry(self, drift: float, recursion_depth: int):
        data = {
            "module": "echostack",
            "cycles": self.cycles_run,
            "average_drift": drift,
            "last_error": self.last_error,
            "recursion_depth": recursion_depth,
            "pulse_latency_ms": self.last_latency
        }
        with open(self.telemetry_path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
