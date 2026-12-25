# echostack_module/tests/test_exports.py

"""
Export Integrity Test
Validates that all public exports from echostack_module/__init__.py are accessible and functional.
"""

import unittest
import echostack_module as em

class ExportTest(unittest.TestCase):

    def test_seed_vaults_loaded(self):
        self.assertIsInstance(em.seed_vaults, dict)
        self.assertGreater(len(em.seed_vaults), 0)

    def test_logic_filter_accessible(self):
        result = em.apply_logic_filter("This is a paradox.")
        self.assertIn("principle_used", result)
        self.assertIn("paradox_triggered", result)

    def test_epistemic_overlay_accessible(self):
        result = em.apply_epistemic_overlay("Every event has a cause.")
        self.assertIn("reasoning_type", result)
        self.assertIn("reflex_tier", result)

    def test_trace_router_accessible(self):
        result = em.route_trace("Innate concepts shape experience.")
        self.assertIn("route", result)
        self.assertIn("seed", result)

if __name__ == "__main__":
    unittest.main()
