"""
Tests for modules.
"""
import pytest
from modules.ethics_overlay import EthicsOverlay
from modules.gyro_trace import GyroTrace
from modules.memory_vault import MemoryVault
import os

def test_ethics_overlay():
    overlay = EthicsOverlay()
    context = {"action": "proceed", "stakeholders": ["user1", "user2"], "autonomous": True}
    result = overlay.evaluate_ethics(context)
    assert "score" in result
    assert result["recommendation"] in ["proceed", "review"]

def test_gyro_trace():
    trace = GyroTrace("test_trace.log")
    trace.record_trace({"x": 0.1, "y": 0.2}, {"state": "active"})
    assert len(trace.get_recent_traces()) > 0
    signal = trace.get_signal()
    assert "drift" in signal
    # Clean up
    if os.path.exists("test_trace.log"):
        os.remove("test_trace.log")

def test_memory_vault():
    vault = MemoryVault("test_vault.json")
    vault.store_memory("test_key", {"data": "value"})
    retrieved = vault.retrieve_memory("test_key")
    assert retrieved == {"data": "value"}
    signal = vault.get_signal()
    assert "confidence" in signal
    # Clean up
    if os.path.exists("test_vault.json"):
        os.remove("test_vault.json")
