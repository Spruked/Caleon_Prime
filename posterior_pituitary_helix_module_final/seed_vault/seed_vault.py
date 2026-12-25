"""
Seed Vault
Stores immutable core axioms—used as foundational truths in reasoning.
"""

from typing import List, Dict

class SeedVault:
    def __init__(self):
        self.axioms: Dict[str, List[str]] = {
            "non_monotonic": [],
            "monotonic": [],
            "a_priori": [],
            "a_posteriori": [],
            "self_awareness": []
        }

    def add_axiom(self, category: str, line: str):
        if category not in self.axioms:
            raise ValueError("Invalid axiom category.")
        self.axioms[category].append(line)

    def get_axioms(self, category: str) -> List[str]:
        return self.axioms.get(category, [])

    def all_axioms(self) -> Dict[str, List[str]]:
        return self.axioms
