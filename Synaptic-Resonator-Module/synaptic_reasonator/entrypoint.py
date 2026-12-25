# entrypoint.py for synaptic_reasonator
import json
from resonator_core.synaptic_resonator import SynapticResonator

if __name__ == "__main__":
    print("Starting Synaptic Reasonator...")
    sr = SynapticResonator()
    # Example: read input from a file or stdin (for now, just a static example)
    sample_input = {"input": "dockerized test data"}
    result = sr.process(sample_input, telemetry=True)
    print(json.dumps(result, indent=2))
