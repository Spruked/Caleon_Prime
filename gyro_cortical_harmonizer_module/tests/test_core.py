"""
Tests for core components.
"""
import pytest
from core.harmonic_loop import HarmonicLoop
from core.vault_hooks import register_decision
from core.signal_translator import SignalTranslator
import json
import os

def test_harmonic_loop():
    loop = HarmonicLoop()
    helices = {"priority": 1, "action": "proceed", "ethical_flag": False}
    echo = {"priority": 2, "action": "halt", "ethical_flag": True}
    result = loop.process_inputs(helices, echo)
    assert result["escalated"] == True
    assert result["source"] == "Echo"

def test_signal_translator():
    translator = SignalTranslator()
    signal = translator.translate_signal("ethics", {"score": 0.9})
    assert signal["ethical_flag"] == True
    assert signal["action"] == "escalate"

def test_vault_hooks():
    # Test register_decision
    register_decision({"test": "data"})
    assert os.path.exists("vault_decisions.log")
    with open("vault_decisions.log", "r") as f:
        content = f.read()
        assert "test" in content
    # Clean up
    os.remove("vault_decisions.log")
