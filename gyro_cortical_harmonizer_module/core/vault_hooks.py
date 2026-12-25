"""
Vault Hooks: Register decisions from harmonic loop.
"""
import json
import time

def register_decision(decision, log_path="vault_decisions.log"):
	"""
	Register a decision (e.g., log to file or print).
	"""
	entry = {
		"decision": decision,
		"timestamp": time.time()
	}
	try:
		with open(log_path, "a", encoding="utf-8") as f:
			f.write(json.dumps(entry) + "\n")
	except Exception as e:
		print(f"[VaultHooks] Failed to log decision: {e}")
