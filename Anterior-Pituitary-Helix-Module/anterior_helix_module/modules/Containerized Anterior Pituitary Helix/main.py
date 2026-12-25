# main.py
"""
Entry point for the Containerized Anterior Pituitary Helix module.
Demonstrates initialization, action registration, and execution.
"""

import sys
import json
from ... import api

def seek_pleasure(inputs):
	return "PLEASURE PURSUED"

def avoid_pain(inputs):
	return "PAIN AVOIDED"

def explore_curiosity(inputs):
	return "CURIOSITY SATISFIED"

def main():
	# Initialize helix
	api.create_helix(random_seed=42, json_mix_count=5)

	# Register actions
	api.register_action(seek_pleasure, lambda i: i.get("desire", 0) > 0.7, pleasure_weight=1.2, pain_weight=0.5, gladwell_priority=0.8, a_priori_constraints=["REQUIRE_SUFFICIENT_REASON"])
	api.register_action(avoid_pain, lambda i: i.get("danger", 0) > 0.8, pleasure_weight=0.3, pain_weight=1.5, gladwell_priority=0.9, a_priori_constraints=["AVOID_CONTRADICTORY_ACTIONS"])
	api.register_action(explore_curiosity, lambda i: i.get("curiosity", 0) > 0.6, pleasure_weight=0.8, pain_weight=0.4, gladwell_priority=0.6)

	# Accept input from command line or use default
	if len(sys.argv) > 1:
		try:
			inputs = json.loads(sys.argv[1])
		except Exception:
			print("Invalid input JSON. Using default.")
			inputs = {"desire": 0.8, "danger": 0.2, "curiosity": 0.6, "certainty": 0.3}
	else:
		inputs = {"desire": 0.8, "danger": 0.2, "curiosity": 0.6, "certainty": 0.3}

	# Run helix
	result = api.execute_helix(inputs)
	print("\nHelix Result (canonical a_priori export):")
	print(json.dumps(result["exports"]["canonical"]["a_priori"], indent=2))

if __name__ == "__main__":
	main()
