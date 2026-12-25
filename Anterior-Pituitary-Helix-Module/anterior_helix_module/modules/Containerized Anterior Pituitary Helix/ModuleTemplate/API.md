# Anterior Pituitary Helix Module API

This document describes the API for the Anterior Pituitary Helix module. It covers the Python interface for initializing, configuring, and running the helix logic, as well as registering actions and retrieving results.

---

## Overview

The Anterior Pituitary Helix module provides a programmable reasoning engine inspired by philosophical and cognitive frameworks. It is designed for integration with other Python modules or as a backend for higher-level services.

---

## Python API

### 1. Initialization

Create a new helix instance:

```python
from anterior_helix_module import api

helix = api.create_helix(
	turn_length=10,
	bond_threshold=0.40,
	base_reiterations=5,
	conflict_reiterations=10,
	harmonizer_cb=None,  # Optional callback for conflict escalation
	random_seed=None,
	json_mix_count=4,
	vaults=None,
	reflection_vault_path="anterior_reflection_vault.json"
)
```

### 2. Registering Actions

Register actions (decision steps) with optional conditions and weights:

```python
def seek_pleasure(inputs):
	return "PLEASURE PURSUED"

api.register_action(
	action=seek_pleasure,
	condition=lambda i: i.get("desire", 0) > 0.7,
	pleasure_weight=1.2,
	pain_weight=0.5,
	gladwell_priority=0.8,
	a_priori_constraints=["REQUIRE_SUFFICIENT_REASON"]
)
```

### 3. Executing the Helix

Run the helix logic with input data:

```python
inputs = {"desire": 0.8, "danger": 0.2, "curiosity": 0.6, "certainty": 0.3}
result = api.execute_helix(inputs)
print(result)
```

### 4. Accessing Results

The result is a dictionary containing:
- `mirror_report`: Posterior helix feedback (if enabled)
- `exports`: JSON exports for various philosophical frameworks (Kant, Locke, nonmonotonic, a priori, Gladwell)

---

## Extension Points

- **Custom Actions:** Register any callable as an action, with custom logic and conditions.
- **Harmonizer Callback:** Provide a callback to handle high-conflict or escalation scenarios.
- **Vaults:** Integrate custom knowledge vaults for a priori, a posteriori, or reflection-based reasoning.

---

## Example

```python
import anterior_helix_module.api as api

def explore_curiosity(inputs):
	return "CURIOSITY SATISFIED"

api.create_helix(random_seed=42)
api.register_action(explore_curiosity, lambda i: i.get("curiosity", 0) > 0.6, pleasure_weight=0.8, pain_weight=0.4)
result = api.execute_helix({"curiosity": 0.7})
print(result["exports"]["canonical"]["a_priori"])
```

---

## Notes

- The module is designed for programmatic use. For REST or web API integration, wrap these functions in a web framework (e.g., Flask, FastAPI).
- For advanced reasoning, see the full class documentation in `anterior_pituitary_helix.py`.

---

## License

See LICENSE file for details.
