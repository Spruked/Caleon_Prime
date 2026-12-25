"""
Signal Translator: Translates raw signals from modules into standardized inputs for harmonic loop.
"""
import logging
import json

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class SignalTranslator:
    def __init__(self, config=None):
        self.config = config or {}
        self.translation_rules = self.config.get("translation_rules", {
            "ethics": {"threshold": 0.8, "priority": 3},
            "gyro": {"threshold": 0.5, "priority": 2},
            "memory": {"threshold": 0.7, "priority": 1}
        })

    def translate_signal(self, module_name, raw_signal):
        """
        Translate raw signal from a module into standardized format.
        Args:
            module_name (str): Name of the module (e.g., 'ethics', 'gyro', 'memory')
            raw_signal (dict): Raw signal data
        Returns:
            dict: Standardized signal with 'priority', 'action', 'ethical_flag'
        """
        try:
            if module_name not in self.translation_rules:
                logger.warning(f"Unknown module: {module_name}")
                return {"priority": 0, "action": "noop", "ethical_flag": False}

            rule = self.translation_rules[module_name]
            priority = rule["priority"]
            threshold = rule["threshold"]

            # Example translation logic
            if module_name == "ethics":
                ethical_flag = raw_signal.get("score", 0) > threshold
                action = "escalate" if ethical_flag else "proceed"
            elif module_name == "gyro":
                action = "adjust" if raw_signal.get("drift", 0) > threshold else "stable"
                ethical_flag = False
            elif module_name == "memory":
                action = "recall" if raw_signal.get("confidence", 0) > threshold else "ignore"
                ethical_flag = False
            else:
                action = "noop"
                ethical_flag = False

            standardized = {
                "priority": priority,
                "action": action,
                "ethical_flag": ethical_flag,
                "module": module_name
            }
            logger.info(f"Translated signal from {module_name}: {standardized}")
            return standardized
        except Exception as e:
            logger.error(f"Error translating signal from {module_name}: {e}")
            return {"priority": 0, "action": "error", "ethical_flag": False}

    def batch_translate(self, signals_dict):
        """
        Translate multiple signals at once.
        Args:
            signals_dict (dict): {module_name: raw_signal}
        Returns:
            dict: {module_name: standardized_signal}
        """
        return {module: self.translate_signal(module, signal) for module, signal in signals_dict.items()}
