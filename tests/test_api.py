"""
Basic tests for the TrustCredo ID Verify API.
Usage: pytest tests/
"""
import pytest
from fastapi.testclient import TestClient
from unittest.mock import patch, MagicMock

# Set required env vars before importing app
import os
os.environ.setdefault("NEON_DATABASE_URL", "postgresql://test:test@localhost/test")
os.environ.setdefault("API_KEY", "test-key")

from main import app

client = TestClient(app)
HEADERS = {"X-API-Key": "test-key"}

def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"

def test_verify_requires_api_key():
    r = client.post("/verify", json={"first_name": "John", "last_name": "Doe"})
    assert r.status_code == 401

@patch("app.api.verify.screen_name")
@patch("app.api.verify.get_connection")
def test_verify_clean_name(mock_conn, mock_screen):
    mock_screen.return_value = {
        "queried_name":   "John Doe",
        "match_found":    False,
        "match_score":    0,
        "match_detail":   None,
        "lists_screened": ["OFAC_SDN", "OFAC_CONSOLIDATED"],
        "screened_at":    "2025-01-01T00:00:00+00:00",
    }
    mock_cur = MagicMock()
    mock_conn.return_value.__enter__ = lambda s: mock_conn.return_value
    mock_conn.return_value.cursor.return_value = mock_cur

    r = client.post("/verify", json={"first_name": "John", "last_name": "Doe"}, headers=HEADERS)
    assert r.status_code == 200
    data = r.json()
    assert data["overall_risk"] == "LOW"
    assert data["watchlist"]["match_found"] is False

def test_screen_requires_api_key():
    r = client.get("/screen/John Doe")
    assert r.status_code == 401

def test_ingestion_status_requires_api_key():
    r = client.get("/ingestion/status")
    assert r.status_code == 401
