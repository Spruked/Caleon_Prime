"""
Gyro-Cortical Harmonizer
- Central resolution loop for symbolic decision alignment
- Integrates harmonic reasoning, signal translation, memory tracing, and ethical filters
- Outputs phonatory-ready decision payload
"""

import json
import time
import logging
from pathlib import Path
from core.harmonic_loop import HarmonicLoop
from core.signal_translator import SignalTranslator
from modules.ethics_overlay import EthicsOverlay
from modules.gyro_trace import GyroTrace
from modules.memory_vault import MemoryVault

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class GyroCorticalHarmonizer:
    def __init__(self, config_path="gyro_config.json", audit_log_path="gyro_cortical_harmonizer_audit.log"):
        self.config = self._load_config(config_path)
        self.tolerance_window = self.config.get("drift_tolerance", 5.0)
        self.resonance_threshold = self.config.get("resonance_threshold", 0.95)
        self.audit_log_path = audit_log_path

        # Core logic modules
        self.harmonic_loop = HarmonicLoop()
        self.signal_translator = SignalTranslator(self.config)
        self.ethics_overlay = EthicsOverlay()
        self.gyro_trace = GyroTrace()
        self.memory_vault = MemoryVault()

        # Load seed vault for philosophical resolution
        self.seed_vault = self._load_seed_vault()

        logger.info("[GyroHarmonizer] Modules and seed vault initialized.")

    def _load_config(self, config_path):
        try:
            with open(config_path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception as e:
            logger.error(f"[Config] Load failed: {e}")
            return {}

    def _load_seed_vault(self):
        """Load seed vault from seed_vault directory."""
        seed_vault = {}
        vault_path = Path("seed_vault")

        if not vault_path.exists():
            logger.warning("[SeedVault] Directory not found")
            return seed_vault

        # Load seeds in the order specified in config
        seed_order = self.config.get("seed_logic_order", [])

        for seed_name in seed_order:
            seed_file = vault_path / f"seed_{seed_name.split('_')[1].lower()}.json"
            if seed_file.exists():
                try:
                    with open(seed_file, "r", encoding="utf-8") as f:
                        seed_data = json.load(f)
                        seed_vault[seed_name] = seed_data
                        logger.info(f"[SeedVault] Loaded: {seed_name}")
                except Exception as e:
                    logger.error(f"[SeedVault] Failed to load {seed_name}: {e}")
            else:
                logger.warning(f"[SeedVault] File not found: {seed_file}")

        return seed_vault

    def _apply_seed_logic(self, all_inputs, initial_decision, drift):
        """
        Apply seed vault logic in order for final philosophical resolution.
        Uses all available seeds to determine final action and phonatory dispatch.
        """
        seeds_applied = []
        final_action = initial_decision.get("action", "noop")
        certainty = 0.5
        resonance = "Stable"
        dispatch = False
        verdict_type = "conditional"

        # Apply each seed in order for comprehensive philosophical evaluation
        for seed_name, seed_data in self.seed_vault.items():
            try:
                seed_result = self._evaluate_seed(seed_data, all_inputs, initial_decision, drift)
                if seed_result.get("applied", False):
                    seeds_applied.append(seed_name)
                    final_action = seed_result.get("action", final_action)
                    certainty = max(certainty, seed_result.get("certainty", 0.5))
                    verdict_type = seed_result.get("verdict_type", verdict_type)

                    # Update resonance based on seed evaluation
                    if seed_result.get("resonance") == "Unstable":
                        resonance = "Unstable"

                    # Determine phonatory dispatch based on seed logic
                    if seed_result.get("dispatch", False):
                        dispatch = True

            except Exception as e:
                logger.error(f"[SeedLogic] Error applying {seed_name}: {e}")

        # Final philosophical determination
        if certainty >= self.resonance_threshold:
            dispatch = True
            resonance = "Stable"
            verdict_type = "philosophical_consensus"
        else:
            resonance = "Unstable"
            dispatch = False
            verdict_type = "philosophical_divergence"

        return {
            "action": final_action,
            "resonance": resonance,
            "dispatch": dispatch,
            "seeds_applied": seeds_applied,
            "certainty": certainty,
            "verdict_type": verdict_type
        }

    def _evaluate_seed(self, seed_data, all_inputs, decision, drift):
        """
        Evaluate a single philosophical seed against current context.
        """
        result = {"applied": False, "certainty": 0.0}

        # Extract reasoning type from seed metadata
        reasoning_type = seed_data.get("reasoning_type", "general")
        philosopher = seed_data.get("philosopher", "").lower()

        # Apply appropriate philosophical logic
        if reasoning_type == "transcendental" or "kant" in philosopher:
            result = self._evaluate_kantian_logic(seed_data, all_inputs, decision)
        elif reasoning_type == "empirical" or philosopher in ["hume", "locke"]:
            result = self._evaluate_empirical_logic(seed_data, all_inputs, decision, drift)
        elif reasoning_type == "rationalist" or "spinoza" in philosopher:
            result = self._evaluate_rationalist_logic(seed_data, all_inputs, decision)
        elif "taleb" in philosopher:
            result = self._evaluate_antifragile_logic(seed_data, all_inputs, decision, drift)
        elif "gladwell" in philosopher:
            result = self._evaluate_sociological_logic(seed_data, all_inputs, decision)
        elif "deductive" in seed_data.get("vault_name", "").lower():
            result = self._evaluate_deductive_logic(seed_data, all_inputs, decision)
        elif "inductive" in seed_data.get("vault_name", "").lower():
            result = self._evaluate_inductive_logic(seed_data, all_inputs, decision)
        else:
            result = self._evaluate_general_seed(seed_data, all_inputs, decision)

        return result

    def _evaluate_kantian_logic(self, seed_data, all_inputs, decision):
        """Apply Kantian categorical imperative logic."""
        ethical_flag = decision.get("ethical_flag", False)
        if ethical_flag:
            return {
                "applied": True,
                "action": "reject",
                "certainty": 0.9,
                "resonance": "Unstable",
                "dispatch": False,
                "verdict_type": "deontological"
            }
        return {
            "applied": True,
            "action": decision.get("action", "proceed"),
            "certainty": 0.7,
            "resonance": "Stable",
            "dispatch": True,
            "verdict_type": "categorical_imperative"
        }

    def _evaluate_empirical_logic(self, seed_data, all_inputs, decision, drift):
        """Apply empirical reasoning (Hume/Locke)."""
        if drift < self.tolerance_window:
            return {
                "applied": True,
                "action": decision.get("action", "proceed"),
                "certainty": 0.8,
                "resonance": "Stable",
                "dispatch": True,
                "verdict_type": "empirical"
            }
        return {
            "applied": True,
            "action": "review",
            "certainty": 0.6,
            "resonance": "Unstable",
            "dispatch": False,
            "verdict_type": "empirical_uncertainty"
        }

    def _evaluate_rationalist_logic(self, seed_data, all_inputs, decision):
        """Apply rationalist logic (Spinoza)."""
        return {
            "applied": True,
            "action": decision.get("action", "proceed"),
            "certainty": 0.85,
            "resonance": "Stable",
            "dispatch": True,
            "verdict_type": "rationalist"
        }

    def _evaluate_antifragile_logic(self, seed_data, all_inputs, decision, drift):
        """Apply antifragile logic (Taleb)."""
        if drift > self.tolerance_window * 2:
            return {
                "applied": True,
                "action": "escalate",
                "certainty": 0.75,
                "resonance": "Unstable",
                "dispatch": True,
                "verdict_type": "antifragile"
            }
        return {
            "applied": True,
            "action": decision.get("action", "proceed"),
            "certainty": 0.7,
            "resonance": "Stable",
            "dispatch": False,
            "verdict_type": "antifragile_stable"
        }

    def _evaluate_sociological_logic(self, seed_data, all_inputs, decision):
        """Apply sociological logic (Gladwell)."""
        return {
            "applied": True,
            "action": decision.get("action", "proceed"),
            "certainty": 0.65,
            "resonance": "Stable",
            "dispatch": True,
            "verdict_type": "sociological"
        }

    def _evaluate_deductive_logic(self, seed_data, all_inputs, decision):
        """Apply deductive logical reasoning."""
        return {
            "applied": True,
            "action": decision.get("action", "proceed"),
            "certainty": 0.9,
            "resonance": "Stable",
            "dispatch": True,
            "verdict_type": "deductive"
        }

    def _evaluate_inductive_logic(self, seed_data, all_inputs, decision):
        """Apply inductive logical reasoning."""
        return {
            "applied": True,
            "action": decision.get("action", "proceed"),
            "certainty": 0.7,
            "resonance": "Stable",
            "dispatch": True,
            "verdict_type": "inductive"
        }

    def _evaluate_general_seed(self, seed_data, all_inputs, decision):
        """Fallback seed evaluation."""
        return {
            "applied": True,
            "action": decision.get("action", "proceed"),
            "certainty": 0.5,
            "resonance": "Stable",
            "dispatch": False,
            "verdict_type": "general"
        }

    def final_alignment(self, all_inputs):
        """
        Perform final symbolic decision alignment.
        Aggregates signals, resolves spin cycles, outputs phonatory packet.
        """
        try:
            ethics_signal = self.ethics_overlay.get_signal()
            gyro_signal = self.gyro_trace.get_signal()
            memory_signal = self.memory_vault.get_signal()

            # Translate and normalize signals
            translated_signals = self.signal_translator.batch_translate({
                "ethics": ethics_signal,
                "gyro": gyro_signal,
                "memory": memory_signal
            })

            # Feed translated ethics + gyro into harmonizer
            helices_input = translated_signals.get("ethics", {})
            echo_input = translated_signals.get("gyro", {})
            decision = self.harmonic_loop.process_inputs(helices_input, echo_input)

            # Internal symbolic alignment
            drift = self._calculate_drift(all_inputs)

            # Apply seed vault logic for final philosophical resolution
            seed_resolution = self._apply_seed_logic(all_inputs, decision, drift)
            glyph_resonance = seed_resolution.get("resonance", "Stable")

            result = {
                "final_verdict": seed_resolution.get("action", decision.get("action", "noop")),
                "verdict_type": seed_resolution.get("verdict_type", "philosophical"),
                "glyph_resonance": glyph_resonance,
                "drift_score": drift,
                "phonatory_dispatch": seed_resolution.get("dispatch", False),
                "seed_logic_applied": seed_resolution.get("seeds_applied", []),
                "certainty": seed_resolution.get("certainty", 0.5),
                "timestamp": time.time(),
                "signal_map": translated_signals
            }

            # Log + record trace
            self._log_audit({"input": all_inputs, "decision": decision, "result": result})
            self.gyro_trace.record_trace({"drift": drift}, {"decision": decision.get("action")})

            return result
        except Exception as e:
            logger.error(f"[Harmonizer] Alignment error: {e}")
            return {
                "final_verdict": "error",
                "verdict_type": "error",
                "glyph_resonance": "Unstable",
                "drift_score": 0.0,
                "phonatory_dispatch": False
            }

    def _calculate_drift(self, all_inputs):
        """Stub: Returns symbolic drift from expected vault alignment"""
        return 0.002

    def _log_audit(self, entry):
        try:
            with open(self.audit_log_path, "a", encoding="utf-8") as f:
                f.write(json.dumps(entry) + "\n")
        except Exception:
            pass

    def to_phonatory_payload(self, result):
        """
        Map symbolic result to phonatory-ready payload
        """
        return {
            "utterance": result["final_verdict"],
            "glyph_resonance": result["glyph_resonance"],
            "drift": result["drift_score"],
            "dispatchable": result["phonatory_dispatch"],
            "tone": "calm" if result["glyph_resonance"] == "Stable" else "urgent"
        }


if __name__ == "__main__":
    harmonizer = GyroCorticalHarmonizer()
    print("[GyroHarmonizer] CLI loop. Input JSON or type 'exit'.")
    while True:
        try:
            user_input = input("Input> ").strip()
            if user_input.lower() == "exit":
                break
            if not user_input:
                continue
            all_inputs = json.loads(user_input)
            if not isinstance(all_inputs, dict):
                print("[Error] Input must be JSON object.")
                continue
            result = harmonizer.final_alignment(all_inputs)
            phonatory = harmonizer.to_phonatory_payload(result)
            print(json.dumps(phonatory, indent=2))
        except json.JSONDecodeError:
            print("[Error] Invalid JSON.")
        except KeyboardInterrupt:
            print("\n[CLI] Exiting...")
            break
        except Exception as e:
            print(f"[Error] {e}")
