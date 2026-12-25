# api.py
"""
API for the Anterior Pituitary Helix module.
Provides a clean interface for initializing, configuring, and running the helix logic.
"""

from typing import Any, Callable, Dict, Optional, List
from .modules.anterior_pituitary_helix import AnteriorPituitaryHelix

# Singleton instance (optional, for simple use cases)
_helix_instance: Optional[AnteriorPituitaryHelix] = None

def create_helix(
	turn_length: int = 10,
	bond_threshold: float = 0.40,
	base_reiterations: int = 5,
	conflict_reiterations: int = 10,
	harmonizer_cb: Optional[Callable[[Dict[str, Any]], None]] = None,
	random_seed: Optional[int] = None,
	json_mix_count: int = 4,
	vaults: Optional[Dict[str, Any]] = None,
	reflection_vault_path: str = "anterior_reflection_vault.json"
) -> AnteriorPituitaryHelix:
	"""
	Create and return a new AnteriorPituitaryHelix instance.
	"""
	global _helix_instance
	_helix_instance = AnteriorPituitaryHelix(
		turn_length=turn_length,
		bond_threshold=bond_threshold,
		base_reiterations=base_reiterations,
		conflict_reiterations=conflict_reiterations,
		harmonizer_cb=harmonizer_cb,
		random_seed=random_seed,
		json_mix_count=json_mix_count,
		vaults=vaults,
		reflection_vault_path=reflection_vault_path
	)
	return _helix_instance

def get_helix() -> AnteriorPituitaryHelix:
	"""
	Get the current singleton helix instance, or raise an error if not created.
	"""
	if _helix_instance is None:
		raise RuntimeError("Helix instance not created. Call create_helix() first.")
	return _helix_instance

def register_action(
	action: Callable[[Dict[str, Any]], Any],
	condition: Optional[Callable[[Dict[str, Any]], bool]] = None,
	pleasure_weight: float = 1.0,
	pain_weight: float = 1.0,
	gladwell_priority: float = 0.5,
	a_priori_constraints: Optional[List[str]] = None
) -> None:
	"""
	Register a new action with the helix instance.
	"""
	helix = get_helix()
	helix.add_main_logic(
		action=action,
		condition=condition,
		pleasure_weight=pleasure_weight,
		pain_weight=pain_weight,
		gladwell_priority=gladwell_priority,
		a_priori_constraints=a_priori_constraints or []
	)

def execute_helix(inputs: Dict[str, Any]) -> Dict[str, Any]:
	"""
	Execute the helix logic with the given inputs and return the result.
	"""
	helix = get_helix()
	return helix.execute(inputs)

# Example usage (for testing or integration)
if __name__ == "__main__":
	def seek_pleasure(inputs):
		return "PLEASURE PURSUED"
	def avoid_pain(inputs):
		return "PAIN AVOIDED"
	def explore_curiosity(inputs):
		return "CURIOSITY SATISFIED"

	create_helix(random_seed=42, json_mix_count=5)
	register_action(seek_pleasure, lambda i: i.get("desire", 0) > 0.7, pleasure_weight=1.2, pain_weight=0.5, gladwell_priority=0.8, a_priori_constraints=["REQUIRE_SUFFICIENT_REASON"])
	register_action(avoid_pain, lambda i: i.get("danger", 0) > 0.8, pleasure_weight=0.3, pain_weight=1.5, gladwell_priority=0.9, a_priori_constraints=["AVOID_CONTRADICTORY_ACTIONS"])
	register_action(explore_curiosity, lambda i: i.get("curiosity", 0) > 0.6, pleasure_weight=0.8, pain_weight=0.4, gladwell_priority=0.6)

	result = execute_helix({"desire": 0.8, "danger": 0.2, "curiosity": 0.6, "certainty": 0.3})
	print(f"\nAPI result keys: {list(result.keys())}")
