"""Tests for the FastAPI endpoints."""

from fastapi.testclient import TestClient

from web.main import app

client = TestClient(app)


def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_valid_scan():
    payload = {
        "items": [
            {"name": "Pesto Pasta", "description": "basil, pine nuts, parmesan"}
        ]
    }
    response = client.post("/api/scan", json=payload)
    assert response.status_code == 200
    data = response.json()["results"][0]
    assert data["verdict"] == "CHECK"
    assert data["matches"][0]["term"] == "pesto"
    assert "start" in data["matches"][0]
    assert "end" in data["matches"][0]


def test_empty_items_returns_422():
    response = client.post("/api/scan", json={"items": []})
    assert response.status_code == 422


def test_too_many_items_returns_422():
    payload = {"items": [{"name": "rice"} for _ in range(201)]}
    response = client.post("/api/scan", json=payload)
    assert response.status_code == 422


def test_name_too_long_returns_422():
    payload = {"items": [{"name": "a" * 201}]}
    response = client.post("/api/scan", json=payload)
    assert response.status_code == 422


def test_indonesian_item_verdict():
    payload = {"items": [{"name": "Bawang Goreng"}]}
    response = client.post("/api/scan", json=payload)
    assert response.status_code == 200
    assert response.json()["results"][0]["verdict"] == "RISKY"
