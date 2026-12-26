"""caleon_core_immutable has not been found. Use it when present; otherwise record that there is no core reference."""
try:
    from caleon_core_immutable import get_caleon_core_immutable
except ImportError:
    def get_caleon_core_immutable():
        return {"core_sequence_id": None}
