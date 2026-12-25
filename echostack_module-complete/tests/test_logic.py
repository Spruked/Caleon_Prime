# echostack_module/tests/test_logic.py

"""
Logic Filter Test
Validates principle detection and paradox handling in echo_logic_filter.py.
"""

import unittest
from echostack_module.echo_logic_filter import apply_logic_filter

class LogicFilterTest(unittest.TestCase):

    def test_detect_simplest_sufficient_cause(self):
        payload = "The simplest explanation is usually correct."
        result = apply_logic_filter(payload)
        self.assertIn("principle_used", result)
        self.assertEqual(result["principle_used"], "Simplest Sufficient Cause")

    def test_detect_paradox_trigger(self):
        payload = "This statement is false."
        result = apply_logic_filter(payload)
        self.assertIn("paradox_triggered", result)
        self.assertNotEqual(result["paradox_triggered"], "None")

    def test_seed_reference(self):
        payload = "Eliminate unnecessary complexity."
        result = apply_logic_filter(payload)
        self.assertEqual(result["seed"], "seed_ockhams_filter.json")

    def test_performance_metrics_presence(self):
        payload = "Prefer minimal viable inference."
        result = apply_logic_filter(payload)
        self.assertIn("performance_metrics", result)
        self.assertIn("paradox_triggered", result)

if __name__ == "__main__":
    unittest.main()
