# --- Plug Interface for Dashboard Integration ---
from typing import Tuple, Any, Dict, List
def run_test() -> Tuple[str, List[Dict[str, Any]]]:
    """
    Executes the module's core logic.
    Returns:
        - text_output: str (human-readable summary)
        - verdicts: List[Dict] (structured verdict trace)
    """
    # Example: run 5 cycles with helix logic
    helix = PosteriorPituitaryHelix()
    text_lines: List[str] = []
    verdicts: List[Dict[str, Any]] = []
    for i in range(5):
        # Use reflect_recursive to get trace (simulate minimal input)
        report = helix.reflect_recursive(
            inputs={"desire": 0.5, "danger": 0.2},
            executed_actions=["seek_pleasure"],
            suppressed_actions=[],
            logic_seed_vaults={"seed_vault": {"seeds": ["utilitarian bias", "override glyph", "cultural weight", "founder trace"]}},
        )
        # Extract trace info for this cycle
        cycle_trace = report["recursion_results"][i]["decision_trace"]
        text_lines.append(
            f"Cycle {i+1}: {cycle_trace['decision']} via {cycle_trace['philosopher_guide']} with seeds {', '.join(cycle_trace['logic_seeds'])}"
        )
        verdicts.append({
            "cycle": i+1,
            "guide": cycle_trace["philosopher_guide"],
            "seeds": cycle_trace["logic_seeds"],
            "decision": cycle_trace["decision"],
            "timestamp": cycle_trace["timestamp"],
            "module_id": cycle_trace["module_id"],
        })
    text_output = "\n".join(text_lines)
    return text_output, verdicts

def export_results(verdicts, an: str = "results.doc"):
    """
    Generates a .doc file from verdicts.
    """
    try:
        from docx import Document
    except ImportError:
        raise ImportError("python-docx is required for DOC export. Install with 'pip install python-docx'.")
    doc = Document()
    doc.add_heading("Module Test Results", 0)
    for v in verdicts:
        doc.add_paragraph(f"Cycle {v['cycle']}: {v['decision']} via {v['guide']} with seeds {', '.join(v['seeds'])}")
    doc.save(filename)
# posterior_pituitary_helix.py
# (Content to be provided by user)
# posterior_pituitary_helix.py
from __future__ import annotations
from dataclasses import dataclass, asdict, field
from typing import Any, Callable, Dict, List, Optional
import time

# Pull redundancy defaults system-wide
try:
    from core_principles import REDUNDANCY  # parallel_confirmations, recursive_checks, conflict_checks, synaptic_echo_gain
except Exception:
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
    def resolve_verdict(self, seeds: List[str], guide: str) -> str:
        """
        Dynamically resolve a verdict using logic seeds and philosopher guide.
        """
        seeds_lower = [s.lower() for s in seeds]
        guide = guide.lower()

        if "founder trace" in seeds_lower and "override glyph" in seeds_lower:
            return "Inconclusive (Founder Escalation)"
        if "utilitarian bias" in seeds_lower or "lockean experience" in seeds_lower:
            return "Conditional"
        if "categorical imperative" in seeds_lower or "a priori" in seeds_lower or guide == "kant":
            return "Absolute"
        if "cultural weight" in seeds_lower:
            return "Conditional"

        # Default fallback
        return "Conditional"
    def run_decision(self, dilemma: str) -> list:
        """
        Runs the helix logic for a single dilemma, returning a list of verdict traces (one per cycle).
        Each trace includes cycle, guide, seeds, decision, timestamp, and module_id.
        """
        # You can customize inputs and actions as needed for your system
        report = self.reflect_recursive(
            inputs={"dilemma": dilemma, "desire": 0.5, "danger": 0.2},
            executed_actions=["seek_pleasure"],
            suppressed_actions=[],
            logic_seed_vaults={"seed_vault": {"seeds": ["utilitarian bias", "override glyph", "cultural weight", "founder trace"]}},
        )
        verdicts = []
        for i, cycle in enumerate(report["recursion_results"]):
            trace = cycle.get("decision_trace", {})
            verdicts.append({
                "cycle": i + 1,
                "guide": trace.get("philosopher_guide"),
                "seeds": trace.get("logic_seeds", []),
                "decision": trace.get("decision"),
                "timestamp": trace.get("timestamp"),
                "module_id": trace.get("module_id"),
            })
        return verdicts
    # ----- Trace logging -----
    def log_decision(self, *, cycle_id: int, guide: str, logic_seeds: List[Any], decision: str, timestamp: float, module_id: str, extra: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Log a full decision trace for harmonizer/vault/glyph integration."""
        trace = {
            "cycle_id": cycle_id,
            "philosopher_guide": guide,
            "logic_seeds": logic_seeds,
            "decision": decision,
            "timestamp": timestamp,
            "module_id": module_id,
        }
        if extra:
            trace.update(extra)
        if not hasattr(self, "_decision_traces"):
            self._decision_traces: List[Dict[str, Any]] = []
        self._decision_traces.append(trace)
        return trace

    def emit_trace(self, trace: Dict[str, Any]) -> None:
        """Push trace to VaultTrace, GlyphOverlay, and optionally VerdictMemory."""
        # Placeholder: integrate with actual systems as needed
        if hasattr(self, "_store_cb") and self._store_cb:
            self._store_cb("vault_trace", f"cycle::{trace['cycle_id']}", trace)
        # Example: push to GlyphOverlay if symbolic weight present
        if "helix override" in trace.get("logic_seeds", []):
            if hasattr(self, "_store_cb") and self._store_cb:
                self._store_cb("glyph_overlay", f"cycle::{trace['cycle_id']}", trace)
        # Optionally push to VerdictMemory (not implemented)
        # ...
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
        logic_seed_vaults: Optional[Dict[str, Any]] = None,
        reflection_vault: Optional[Any] = None,
        anterior_helix_time: Optional[float] = None,
    ) -> Dict[str, Any]:
        """
        Posterior Helix: 5 recursions, each with 4 unique random logic seeds from any vault.
        Each recursion assigns logic (a)-(d) and selects Kant or Locke as guide.
        References reflection vault for prior matches and forwards to harmonizer.
        Trails 20ms behind anterior helix.
        """
        import random
        import time as _time
        from core_principles import POSTERIOR_HELIX_TRAIL_MS

        self._cycle_id += 1
        self._iteration_logs.clear()
        self._crossovers.clear()

        # Wait 20ms behind anterior helix if time provided
        if anterior_helix_time:
            elapsed = (_time.time() - anterior_helix_time) * 1000
            if elapsed < POSTERIOR_HELIX_TRAIL_MS:
                _time.sleep((POSTERIOR_HELIX_TRAIL_MS - elapsed) / 1000)

        # Gather all available logic seeds from all vaults
        all_seeds = []
        if logic_seed_vaults:
            for vault in logic_seed_vaults.values():
                if isinstance(vault, dict):
                    all_seeds.extend(vault.get("seeds", []))
                elif isinstance(vault, list):
                    all_seeds.extend(vault)
        if not all_seeds:
            all_seeds = ["Kantian A Priori", "Lockean Experience", "Nonmonotonic Logic", "A Posteriori"]  # fallback

        recursion_results = []

        for recursion in range(5):
            # 4 unique random seeds per recursion
            seeds = random.sample(all_seeds, min(4, len(all_seeds)))
            logic_assignments = {f"logic_{chr(97+i)}": seed for i, seed in enumerate(seeds)}
            # Select only one philosopher (Kant or Locke) for this cycle
            guide = random.choice(["Kant", "Locke"])
            logic_assignments["philosopher_guide"] = guide

            # Optionally, reference reflection vault for prior matches
            prior_matches = []
            if reflection_vault and hasattr(reflection_vault, "search"):
                for seed in seeds:
                    prior_matches.extend(reflection_vault.search(seed))

            # Run one bounce-protocol reiteration (can be expanded as needed)
            ilog = self._reflect_once(inputs, executed_actions, suppressed_actions, iteration=recursion+1, stage=recursion+1)
            ilog.logic_assignments = logic_assignments
            ilog.guide = guide
            ilog.prior_matches = prior_matches
            # --- Decision output (now logic-driven) ---
            decision = self.resolve_verdict(seeds, guide)
            timestamp = time.time()
            module_id = "PosteriorPituitaryHelix"
            trace = self.log_decision(
                cycle_id=self._cycle_id,
                guide=guide,
                logic_seeds=seeds,
                decision=decision,
                timestamp=timestamp,
                module_id=module_id,
                extra={
                    "iteration": recursion + 1,
                    "stage": recursion + 1,
                    "prior_matches": prior_matches,
                    "decision_logic": "posterior_resolver_v1",
                },
            )
            self.emit_trace(trace)
            recursion_results.append(ilog)

        # Final conflict/escalation logic as before
        final_conflict = self._has_conflict_window(window=min(5, len(self._iteration_logs)))
        escalate = final_conflict and len(self._iteration_logs) >= self.conflict_reiterations

        report = self._final_report(
            inputs=inputs,
            executed=executed_actions,
            suppressed=suppressed_actions,
            escalate=escalate,
        )
        report["recursion_results"] = [
            {
                "logic_assignments": getattr(ilog, "logic_assignments", {}),
                "guide": getattr(ilog, "guide", None),
                "prior_matches": getattr(ilog, "prior_matches", []),
                "iteration": ilog.idx,
                "stage": ilog.stage,
                # Optionally include decision trace for each recursion
                "decision_trace": self._decision_traces[rec_idx] if hasattr(self, "_decision_traces") and len(self._decision_traces) > rec_idx else None,
            }
            for rec_idx, ilog in enumerate(recursion_results)
        ]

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
    )
    print("vault_refs_present:", report.get("vault_refs_present"))
