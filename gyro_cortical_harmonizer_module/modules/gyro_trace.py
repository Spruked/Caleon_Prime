"""
Gyro Trace Module: Traces gyroscopic data and system states.
"""
import logging
import time

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class GyroTrace:
    def __init__(self, trace_log_path="gyro_trace.log"):
        self.trace_log_path = trace_log_path
        self.traces = []

    def record_trace(self, gyro_data, system_state):
        """
        Record a trace of gyroscopic data and system state.
        Args:
            gyro_data (dict): Gyro readings (e.g., {'x': 0.1, 'y': 0.2, 'z': 0.3})
            system_state (dict): Current system state
        """
        try:
            trace = {
                "timestamp": time.time(),
                "gyro_data": gyro_data,
                "system_state": system_state,
                "drift": self._calculate_drift(gyro_data)
            }
            self.traces.append(trace)
            logger.info(f"Recorded trace: drift={trace['drift']}")
            self._log_trace(trace)
        except Exception as e:
            logger.error(f"Error recording trace: {e}")

    def _calculate_drift(self, gyro_data):
        """
        Calculate drift from gyro data.
        """
        # Simple drift calculation: sum of absolute values
        return sum(abs(v) for v in gyro_data.values())

    def _log_trace(self, trace):
        try:
            with open(self.trace_log_path, "a", encoding="utf-8") as f:
                f.write(f"{trace}\n")
        except Exception as e:
            logger.error(f"Failed to log trace: {e}")

    def get_recent_traces(self, limit=10):
        """
        Get recent traces.
        """
        return self.traces[-limit:]

    def get_signal(self):
        """
        Generate a signal for the signal translator.
        Returns:
            dict: Raw signal data
        """
        if not self.traces:
            return {"drift": 0.0}
        latest = self.traces[-1]
        return {"drift": latest["drift"]}
