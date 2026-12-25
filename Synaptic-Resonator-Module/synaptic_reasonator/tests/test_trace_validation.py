# test_trace_validation.py
import os
import json
import pytest
from fastapi.testclient import TestClient
from api import app
from resonator_core.synaptic_resonator import SynapticResonator

client = TestClient(app)

# Test verdict format and API

def test_api_verdict_format():
    payload = {"input": {"test": "trace"}, "telemetry": False}
    response = client.post("/reasonate", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert set(data.keys()) == {"node_id", "logic_type", "verdict", "glyph", "timestamp", "confidence"}
    assert isinstance(data["confidence"], float)
    assert data["node_id"].startswith("PYRAMID_") or data["node_id"] == "PYRAMID_FINAL"

# Test CLI entrypoint

def test_entrypoint_verdict_format(tmp_path):
    sr = SynapticResonator()
    result = sr.process({"input": "trace test"}, telemetry=False)
    assert set(result.keys()) == {"node_id", "logic_type", "verdict", "glyph", "timestamp", "confidence"}
    assert isinstance(result["confidence"], float)
    assert result["node_id"].startswith("PYRAMID_") or result["node_id"] == "PYRAMID_FINAL"

# Test vault log file creation

def test_vault_log_creation(tmp_path):
    log_file = tmp_path / "SynapticVault.log"
    sr = SynapticResonator()
    result = sr.process({"input": "trace test"}, telemetry=True)
    # Check if log file was created and contains JSON lines
    assert log_file.exists() or os.path.exists("SynapticVault.log")
    with open(log_file if log_file.exists() else "SynapticVault.log", "r") as f:
        line = f.readline()
        entry = json.loads(line)
        assert "logged_at" in entry
