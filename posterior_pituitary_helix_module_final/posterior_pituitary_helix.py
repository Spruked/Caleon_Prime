# posterior_pituitary_helix.py
from __future__ import annotations
from dataclasses import dataclass, asdict, field
from typing import Any, Callable, Dict, List, Optional
import time

# Pull redundancy defaults system-wide
try:
    from core_principles import REDUNDANCY  # parallel_confirmations, recursive_checks, conflict_checks, synaptic_echo_gain
except ImportError:
    # Fallback if REDUNDANCY is not available from core_principles
    @dataclass(frozen=True)
    class _Fallback:
        parallel_confirmations: int = 3
        recursive_checks: int = 5
        conflict_checks: int = 10
        synaptic_echo_gain: float = 1.0
    REDUNDANCY = _Fallback()

StoreCb = Callable[[str, str, Any], None]         # (helix_type, key, result) → None
HarmonizerCb = Callable[[Dict[str, Any]], None]   # escalation sink


# ---------- Data models ----------

@dataclass
class MirrorPair:
    main_action: str
    mirror_intent: str
    emotion: str
    phase: int                   # position within a helical turn
    bond_strength: float         # 0..1
    echo_score: float            # bond × echo_gain
    vault_refs: List[str] = field(default_factory=list)  # cosmetic: refs to VAULTs available
    crossover: bool = False
    note: str = ""
    iteration: int = 0           # reiteration that produced this pair
    stage: int = 0               # bounce stage label

@dataclass
class IterationLog:
    idx: int
    stage: int
    pairs: List[MirrorPair]
    suppressed: List[str]
    conflict: bool
    ts: float


# ---------- Posterior (mirror) helix ----------

class PosteriorPituitaryHelix:
    """
    Posterior (mirror) strand:
      • Trails the primary for cohesion.
      • Reiterations: base=REDUNDANCY.recursive_checks (5). If conflict → up to REDUNDANCY.conflict_checks (10).
      • Bounce protocol: 1,2,3,2,4,3,5,4,6,… (resonator pyramid).
      • Per-pass pairing: phase, bond_strength, echo_score (=bond×synaptic_echo_gain).
      • Crossovers: detect intent swap for same action across passes.
      • Escalation: persistent conflict → call harmonizer.
      • Final logging: consolidated report; adds VAULT refs per pair; clears state if resolved.
    """

    def __init__(
        self,
        *,
        store_cb: Optional[StoreCb] = None,
        harmonizer_cb: Optional[HarmonizerCb] = None,
        turn_length: int = 10,
        bond_threshold: float = 0.40,
        base_reiterations: Optional[int] = None,
        conflict_reiterations: Optional[int] = None,
        echo_gain: Optional[float] = None,
        vaults: Optional[Dict[str, Any]] = None,   # {'seed_vault': {...}, 'a_priori_vault': {...}, 'a_posteriori_vault': {...}}
    ) -> None:
        # Wiring
        self._store_cb = store_cb
        self._harmonizer_cb = harmonizer_cb

        # Parameters (default from core principles)
        self.turn_length = max(1, int(turn_length))
        self.bond_threshold = float(bond_threshold)
        self.base_reiterations = int(base_reiterations or REDUNDANCY.recursive_checks)
        self.conflict_reiterations = int(conflict_reiterations or REDUNDANCY.conflict_checks)
        self.echo_gain = float(echo_gain or REDUNDANCY.synaptic_echo_gain)

        # VAULT registry (cosmetic exposure in reports)
        self.vaults: Dict[str, Any] = vaults or {}

        # State
        self._rules: Dict[str, Dict[str, Any]] = {}      # action → {intent, emotion, condition}
        self._helical_index = 0
        self._last_intent_for_action: Dict[str, str] = {}
        self._iteration_logs: List[IterationLog] = []
        self._crossovers: List[Dict[str, Any]] = []
        self._cycle_id = 0

    # ----- Wiring setters -----

    def set_store_callback(self, store_cb: StoreCb) -> None:
        self._store_cb = store_cb

    def set_harmonizer_callback(self, harmonizer_cb: HarmonizerCb) -> None:
        self._harmonizer_cb = harmonizer_cb

    def set_vaults(self, **vaults: Any) -> None:
        """Register/override VAULTs (seed_vault=..., a_priori_vault=..., a_posteriori_vault=...)."""
        self.vaults.update(vaults)

    # ----- Complement mapping -----

    def map_complement(
        self,
        action_name: str,
        *,
        intent: str,
        emotion: str,
        condition: Optional[Callable[[Dict[str, Any]], bool]] = None,
    ) -> None:
        self._rules[action_name] = {"intent": intent, "emotion": emotion, "condition": condition}

    # ----- Public entry -----

    def reflect_recursive(
        self,
        inputs: Dict[str, Any],
        executed_actions: List[str],
        suppressed_actions: List[str],
    ) -> Dict[str, Any]:
        """
        Run bounce-protocol reiterations and return the consolidated report.
        Clears state at end if resolved; retains breadcrumbs if escalated.
        """
        self._cycle_id += 1
        self._iteration_logs.clear()
        self._crossovers.clear()

        # First pass: measure conflict
        first = self._reflect_once(inputs, executed_actions, suppressed_actions, iteration=1, stage=1)
        conflict = first.conflict

        limit = self.conflict_reiterations if conflict else self.base_reiterations
        order = self._bounce_order(limit)              # e.g., [1,2,3,2,4,3,5,...]
        # already did stage 1
        for i, stage in enumerate(order[1:], start=2):
            self._reflect_once(inputs, executed_actions, suppressed_actions, iteration=i, stage=stage)
            # sliding window to detect persistence
            if not self._has_conflict_window(window=3) and i >= self.base_reiterations:
                break

        final_conflict = self._has_conflict_window(window=min(5, len(self._iteration_logs)))
        escalate = final_conflict and len(self._iteration_logs) >= self.conflict_reiterations

        report = self._final_report(
            inputs=inputs,
            executed=executed_actions,
            suppressed=suppressed_actions,
            escalate=escalate,
        )

        # Final sink + optional escalation
        if self._store_cb:
            self._store_cb("mirror_final", f"cycle::{self._cycle_id}", report)
        if escalate and self._harmonizer_cb:
            try:
                self._harmonizer_cb({"reason": "persistent_conflict", **report})
            except Exception:
                pass  # never crash on escalation I/O

        # Cleanup
        self._cleanup(keep_minimal=escalate)
        return report

    # ----- One reiteration -----

    def _reflect_once(
        self,
        inputs: Dict[str, Any],
        executed_actions: List[str],
        suppressed_actions: List[str],
        *,
        iteration: int,
        stage: int,
    ) -> IterationLog:
        pairs: List[MirrorPair] = []
        conflict = False

        for act in executed_actions:
            rule = self._rules.get(act)
            if not rule:
                continue
            cond = rule.get("condition")
            if cond and not cond(inputs):
                continue

            phase = self._helical_index % self.turn_length
            bond = self._bond_strength(inputs)
            echo_score = round(bond * self.echo_gain, 6)
            vrefs = self._vault_refs_default()

            pair = MirrorPair(
                main_action=act,
                mirror_intent=rule["intent"],
                emotion=rule["emotion"],
                phase=phase,
                bond_strength=bond,
                echo_score=echo_score,
                vault_refs=vrefs,
                iteration=iteration,
                stage=stage,
            )

            # crossover detection
            prev = self._last_intent_for_action.get(act)
            if prev is not None and prev != rule["intent"]:
                pair.crossover = True
                pair.note = f"intent shift: {prev} → {rule['intent']}"
                self._crossovers.append({
                    "iteration": iteration,
                    "stage": stage,
                    "action": act,
                    "from": prev,
                    "to": rule["intent"],
                    "phase": phase,
                })
            self._last_intent_for_action[act] = rule["intent"]

            pairs.append(pair)
            self._helical_index += 1

            # memory write for this pair
            if self._store_cb:
                self._store_cb(
                    "mirror",
                    rule["intent"],
                    {
                        "emotion": rule["emotion"],
                        "phase": phase,
                        "bond": bond,
                        "echo_score": echo_score,
                        "vault_refs": vrefs,
                        "iteration": iteration,
                        "stage": stage,
                    },
                )

            if bond < self.bond_threshold:
                conflict = True

        # suppressed → conflict + drift notes
        if suppressed_actions:
            conflict = True
            for s in suppressed_actions:
                if self._store_cb:
                    self._store_cb(
                        "mirror",
                        f"drift::{s}",
                        {"status": "suppressed", "iteration": iteration, "stage": stage},
                    )

        ilog = IterationLog(
            idx=iteration,
            stage=stage,
            pairs=pairs,
            suppressed=list(suppressed_actions),
            conflict=conflict,
            ts=time.time(),
        )
        self._iteration_logs.append(ilog)
        return ilog

    # ----- Heuristics -----

    def _bond_strength(self, inputs: Dict[str, Any]) -> float:
        """
        Cohesion heuristic:
          base 0.6 + 0.2*desire - 0.2*danger
          averaged across REDUNDANCY.parallel_confirmations “votes”.
        """
        desire = float(inputs.get("desire", 0.0))
        danger = float(inputs.get("danger", 0.0))
        base = 0.6 + 0.2 * desire - 0.2 * danger
        b = base
        for _ in range(max(1, int(REDUNDANCY.parallel_confirmations)) - 1):
            b = (b + base) / 2.0
        return max(0.0, min(1.0, b))

    def _has_conflict_window(self, window: int = 3) -> bool:
        return any(x.conflict for x in self._iteration_logs[-window:]) if self._iteration_logs else False

    # ----- Bounce protocol -----

    @staticmethod
    def _bounce_order(limit: int) -> List[int]:
        """
        Build: 1,2,3,2,4,3,5,4,6,… truncated to `limit`.
        Rationale: up-triangle sweeps with one-step back-checks.
        """
        seq: List[int] = []
        if limit <= 0:
            return seq
        seed = [1, 2, 3]
        for n in seed:
            seq.append(n)
            if len(seq) >= limit:
                return seq[:limit]
        k = 2
        while len(seq) < limit:
            seq.append(k)
            if len(seq) >= limit:
                break
            seq.append(k + 2)
            k += 1
        return seq[:limit]

    # ----- VAULT refs (cosmetic) -----

    def _vault_refs_default(self) -> List[str]:
        """Return present VAULT keys in canonical order; used to tag each pair."""
        order = ["seed_vault", "a_priori_vault", "a_posteriori_vault"]
        return [k for k in order if k in self.vaults]

    # ----- Final report & cleanup -----

    def _final_report(
        self,
        *,
        inputs: Dict[str, Any],
        executed: List[str],
        suppressed: List[str],
        escalate: bool,
    ) -> Dict[str, Any]:
        return {
            "cycle_id": self._cycle_id,
            "redundancy": {
                "parallel_confirmations": REDUNDANCY.parallel_confirmations,
                "base_reiterations": self.base_reiterations,
                "conflict_reiterations": self.conflict_reiterations,
                "echo_gain": self.echo_gain,
            },
            "iterations": [
                {
                    "idx": il.idx,
                    "stage": il.stage,
                    "conflict": il.conflict,
                    "pairs": [asdict(p) for p in il.pairs],
                    "suppressed": il.suppressed,
                    "ts": il.ts,
                }
                for il in self._iteration_logs
            ],
            "crossovers": list(self._crossovers),
            "executed": list(executed),
            "suppressed": list(suppressed),
            "inputs": dict(inputs),
            "resolved": not escalate,
            "escalate_to_human": escalate,
            "params": {
                "turn_length": self.turn_length,
                "bond_threshold": self.bond_threshold,
            },
            "vault_refs_present": self._vault_refs_default(),   # cosmetic summary
            "helical_index_end": self._helical_index,
            "generated_at": time.time(),
        }

    def _cleanup(self, *, keep_minimal: bool) -> None:
        if keep_minimal:
            self._iteration_logs.clear()
            self._crossovers.clear()
        else:
            self._iteration_logs.clear()
            self._crossovers.clear()
            self._last_intent_for_action.clear()
            # keep helical index to preserve global phase


# ---------- Minimal self-test (optional) ----------
if __name__ == "__main__":
    # Dummy store that prints keys
    def store(helix_type: str, key: str, result: Any) -> None:
        pass

    def harmonizer(payload: Dict[str, Any]) -> None:
        print("[HARMONIZER] escalate:", payload.get("reason"), "iterations:", len(payload.get("iterations", [])))

    posterior = PosteriorPituitaryHelix(store_cb=store, harmonizer_cb=harmonizer, vaults={
        "seed_vault": {"id": "seed:v1"},
        "a_priori_vault": {"id": "apriori:v1"},
        "a_posteriori_vault": {"id": "aposteriori:v1"},
    })

    posterior.map_complement("seek_pleasure", intent="EXPLORE", emotion="ANTICIPATION")
    posterior.map_complement("avoid_pain", intent="WITHDRAW", emotion="CONCERN")

    report = posterior.reflect_recursive(
        {"desire": 0.8, "danger": 0.2, "curiosity": 0.6},
        executed_actions=["seek_pleasure"],
        suppressed_actions=[],
    )
    print("vault_refs_present:", report.get("vault_refs_present"))
