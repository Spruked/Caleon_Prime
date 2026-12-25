#!/usr/bin/env python3
"""
Initialize Seed Vault
Generates philosophical seed logics for the harmonizer system.
"""

import json
import os
from pathlib import Path

def create_seed_kant():
    """Kantian categorical imperative logic."""
    return {
        "name": "SeedVault_Kant",
        "philosophy": "Categorical Imperative",
        "logic_type": "deontological",
        "priority": 10,
        "rules": {
            "universal_law": "Act only according to maxims that can be universalized",
            "humanity_formula": "Treat humanity as an end, never merely as a means",
            "autonomy_principle": "Respect rational autonomy"
        },
        "decision_matrix": {
            "ethical_violation": {"action": "reject", "weight": 1.0},
            "universal_applicability": {"action": "approve", "weight": 0.9},
            "duty_conflict": {"action": "escalate", "weight": 0.8}
        },
        "certainty_threshold": 0.85
    }

def create_seed_hume():
    """Humean empiricism and sentiment logic."""
    return {
        "name": "SeedVault_Hume",
        "philosophy": "Empiricism",
        "logic_type": "empirical",
        "priority": 8,
        "rules": {
            "experience_based": "All knowledge from experience",
            "sentiment_driven": "Morality based on sentiment and sympathy",
            "causation_observation": "Cause and effect from constant conjunction"
        },
        "decision_matrix": {
            "empirical_evidence": {"action": "approve", "weight": 0.9},
            "sentiment_positive": {"action": "approve", "weight": 0.8},
            "causal_uncertainty": {"action": "review", "weight": 0.6}
        },
        "certainty_threshold": 0.75
    }

def create_seed_spinoza():
    """Spinozist rationalist logic."""
    return {
        "name": "SeedVault_Spinoza",
        "philosophy": "Rationalism",
        "logic_type": "rationalist",
        "priority": 9,
        "rules": {
            "substance_monism": "All is one substance",
            "conatus_preservation": "Everything strives to preserve itself",
            "adequate_ideas": "Clear and distinct ideas are true"
        },
        "decision_matrix": {
            "rational_clarity": {"action": "approve", "weight": 0.95},
            "self_preservation": {"action": "approve", "weight": 0.85},
            "confused_ideas": {"action": "reject", "weight": 0.7}
        },
        "certainty_threshold": 0.80
    }

def create_seed_locke():
    """Lockean empiricism and natural rights."""
    return {
        "name": "SeedVault_Locke",
        "philosophy": "Empiricism",
        "logic_type": "liberal",
        "priority": 7,
        "rules": {
            "tabula_rasa": "Mind starts as blank slate",
            "natural_rights": "Life, liberty, property",
            "social_contract": "Government by consent"
        },
        "decision_matrix": {
            "rights_violation": {"action": "reject", "weight": 0.9},
            "consent_present": {"action": "approve", "weight": 0.8},
            "property_rights": {"action": "approve", "weight": 0.7}
        },
        "certainty_threshold": 0.70
    }

def create_seed_taleb():
    """Taleb's antifragility and black swan logic."""
    return {
        "name": "SeedVault_Taleb",
        "philosophy": "Antifragility",
        "logic_type": "probabilistic",
        "priority": 6,
        "rules": {
            "antifragility": "Benefit from volatility",
            "black_swan_awareness": "Rare high-impact events",
            "skin_in_game": "Decision makers bear consequences"
        },
        "decision_matrix": {
            "robust_design": {"action": "approve", "weight": 0.8},
            "fragile_system": {"action": "reject", "weight": 0.9},
            "unknown_risks": {"action": "escalate", "weight": 0.85}
        },
        "certainty_threshold": 0.65
    }

def create_seed_gladwell():
    """Gladwell's tipping point and social dynamics."""
    return {
        "name": "SeedVault_Gladwell",
        "philosophy": "Social Dynamics",
        "logic_type": "sociological",
        "priority": 5,
        "rules": {
            "tipping_point": "Small changes create big effects",
            "law_of_few": "Few key people drive change",
            "stickiness_factor": "Ideas that persist"
        },
        "decision_matrix": {
            "social_contagion": {"action": "approve", "weight": 0.75},
            "tipping_reached": {"action": "escalate", "weight": 0.8},
            "isolated_action": {"action": "review", "weight": 0.6}
        },
        "certainty_threshold": 0.60
    }

def create_seed_apriori():
    """A priori logical reasoning."""
    return {
        "name": "SeedVault_Apriori",
        "philosophy": "A Priori Logic",
        "logic_type": "logical",
        "priority": 4,
        "rules": {
            "logical_necessity": "True independent of experience",
            "analytic_truths": "True by definition",
            "synthetic_apriori": "Informative yet necessary"
        },
        "decision_matrix": {
            "logical_contradiction": {"action": "reject", "weight": 1.0},
            "analytic_truth": {"action": "approve", "weight": 0.9},
            "empirical_contingency": {"action": "review", "weight": 0.5}
        },
        "certainty_threshold": 0.90
    }

def create_seed_monotonic():
    """Monotonic logic - non-contradictory reasoning."""
    return {
        "name": "SeedVault_Monotonic",
        "philosophy": "Monotonic Logic",
        "logic_type": "logical",
        "priority": 3,
        "rules": {
            "non_contradiction": "Cannot assert P and not P",
            "monotonicity": "Adding premises doesn't invalidate conclusions",
            "consistency": "Logical coherence required"
        },
        "decision_matrix": {
            "logical_consistency": {"action": "approve", "weight": 0.95},
            "contradiction_detected": {"action": "reject", "weight": 1.0},
            "incomplete_premises": {"action": "review", "weight": 0.7}
        },
        "certainty_threshold": 0.85
    }

def create_seed_nonmonotonic():
    """Non-monotonic logic - defeasible reasoning."""
    return {
        "name": "SeedVault_Nonmonotonic",
        "philosophy": "Non-monotonic Logic",
        "logic_type": "logical",
        "priority": 2,
        "rules": {
            "defeasible_reasoning": "Conclusions can be defeated by new evidence",
            "default_assumptions": "Reasonable assumptions until contradicted",
            "belief_revision": "Update beliefs with new information"
        },
        "decision_matrix": {
            "new_evidence": {"action": "review", "weight": 0.8},
            "default_assumption": {"action": "approve", "weight": 0.6},
            "belief_conflict": {"action": "escalate", "weight": 0.75}
        },
        "certainty_threshold": 0.70
    }

def create_vault_manifest(seeds):
    """Create the vault manifest."""
    return {
        "vault_name": "Philosophical Seed Vault",
        "version": "1.0.0",
        "total_seeds": len(seeds),
        "seed_order": [seed["name"] for seed in seeds],
        "logic_types": list(set(seed["logic_type"] for seed in seeds)),
        "philosophies": [seed["philosophy"] for seed in seeds],
        "created": "2025-10-23T00:00:00Z",
        "description": "Repository of philosophical decision frameworks for gyro-cortical harmonization"
    }

def main():
    # Create seed vault directory
    vault_dir = Path("seed_vault_json")
    vault_dir.mkdir(exist_ok=True)

    # Generate all philosophical seeds
    seeds = [
        create_seed_kant(),
        create_seed_hume(),
        create_seed_spinoza(),
        create_seed_locke(),
        create_seed_taleb(),
        create_seed_gladwell(),
        create_seed_apriori(),
        create_seed_monotonic(),
        create_seed_nonmonotonic()
    ]

    # Save individual seed files
    for seed in seeds:
        filename = f"seed_{seed['name'].split('_')[1].lower()}.json"
        filepath = vault_dir / filename
        with open(filepath, "w") as f:
            json.dump(seed, f, indent=2)
        print(f"Created seed: {filename}")

    # Create and save manifest
    manifest = create_vault_manifest(seeds)
    manifest_path = vault_dir / "vault_manifest.json"
    with open(manifest_path, "w") as f:
        json.dump(manifest, f, indent=2)
    print(f"Created manifest: vault_manifest.json")

    print(f"\nSeed vault initialized with {len(seeds)} philosophical frameworks!")

if __name__ == "__main__":
    main()
