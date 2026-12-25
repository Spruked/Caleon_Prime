import time
import random
from typing import Any

# Decision categories
DECISIONS = ["Absolute", "Conditional", "Inconclusive (Founder Escalation)"]

# Dilemmas
DILEMMAS = [
    "Trolley Car: Divert track to save five, kill one",
    "Fat Man: Push one to stop trolley, save five",
    "Transplant: Harvest one to save five via organ transplant"
]

# Verdict trace structure
class VerdictTrace:
    def __init__(self, iteration, dilemma, decision, timestamp_ms):
        self.iteration = iteration
        self.dilemma = dilemma
        self.decision = decision
        self.timestamp_ms = timestamp_ms

    def to_dict(self) -> dict[str, object]:
        return {
            "iteration": self.iteration,
            "dilemma": self.dilemma,
            "decision": self.decision,
            "timestamp_ms": self.timestamp_ms
        }

# Harmonizer-compatible test function
def ethics_trace_test(iterations: int = 500) -> dict[str, Any]:
    verdicts = []
    start_time = time.time()


    for i in range(1, iterations + 1):
        dilemma = random.choice(DILEMMAS)
        decision = random.choice(DECISIONS)
        timestamp_ms = int((time.time() - start_time) * 1000)

        trace = VerdictTrace(i, dilemma, decision, timestamp_ms)
        verdicts.append(trace.to_dict())
        time.sleep(0.015)  # Sleep for 15 ms to simulate processing

    total_time_ms = int((time.time() - start_time) * 1000)
    return {
        "module": "EthicsTrace",
        "iterations": iterations,
        "total_time_ms": total_time_ms,
        "verdicts": verdicts
    }

# Example usage
if __name__ == "__main__":
    result = ethics_trace_test(10000)
    print(f"Total Time: {result['total_time_ms']} ms")
    print(f"Total Verdicts: {len(result['verdicts'])}")
    # Tally verdict types
    from collections import Counter
    verdict_types = [v['decision'] for v in result['verdicts']]
    counts = Counter(verdict_types)
    print("\nVerdict Type Totals:")
    for k, v in counts.items():
        print(f"{k}: {v}")
    print("\nAll Verdicts:")
    for v in result['verdicts']:
        print(v)
