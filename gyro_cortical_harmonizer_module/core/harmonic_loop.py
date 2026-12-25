"""
Harmonic Loop: Accepts inputs from Helices and Echo modules, resolves via prioritization/ethical escalation,
registers decisions via vault_hooks.
"""
from core import vault_hooks

class HarmonicLoop:
	def __init__(self, prioritization_order=None):
		# prioritization_order: list of module names in order of priority
		self.prioritization_order = prioritization_order or ["Helices", "Echo"]

	def process_inputs(self, helices_input, echo_input):
		"""
		Accepts input from Helices and Echo modules (could be dicts or objects).
		Returns the resolved decision and registers it via vault_hooks.
		"""
		# Example: Each input is a dict with 'priority' and 'ethical_flag'
		candidates = {
			"Helices": helices_input,
			"Echo": echo_input
		}
		# Prioritization logic: prefer higher priority, escalate if ethical_flag is True
		for module in self.prioritization_order:
			candidate = candidates[module]
			if candidate.get("ethical_flag"):
				decision = {
					"source": module,
					"action": candidate["action"],
					"escalated": True,
					"reason": "Ethical escalation"
				}
				vault_hooks.register_decision(decision)
				return decision
		# Otherwise, pick highest priority
		best = max(candidates.items(), key=lambda x: x[1].get("priority", 0))
		decision = {
			"source": best[0],
			"action": best[1]["action"],
			"escalated": False,
			"reason": "Priority resolution"
		}
		vault_hooks.register_decision(decision)
		return decision
