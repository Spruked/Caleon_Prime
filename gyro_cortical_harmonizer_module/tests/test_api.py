"""
Tests for API endpoints.
"""
import pytest
from api.routes import app
import json

@pytest.fixture
def client():
    app.config['TESTING'] = True
    with app.test_client() as client:
        yield client

def test_health(client):
    response = client.get('/health')
    assert response.status_code == 200
    data = json.loads(response.data)
    assert "status" in data

def test_harmonize(client):
    data = {"Helices": {"priority": 1, "action": "proceed", "ethical_flag": False}}
    response = client.post('/harmonize', json=data)
    assert response.status_code == 200
    result = json.loads(response.data)
    assert "final_verdict" in result

def test_modules(client):
    response = client.get('/modules')
    assert response.status_code == 200
    data = json.loads(response.data)
    assert "modules" in data
