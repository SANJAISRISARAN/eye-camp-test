"""FastAPI smoke tests verifying startup, health, classes, and auth protection."""

from __future__ import annotations

from fastapi.testclient import TestClient

from app.main import app


def test_health_and_public_metadata():
    with TestClient(app) as client:
        resp = client.get("/api/v1/health")
        assert resp.status_code == 200
        body = resp.json()
        assert body["status"] == "ok"
        assert body["model"]["num_classes"] == 5

        cls_resp = client.get("/api/v1/predictions/classes")
        assert cls_resp.status_code == 200
        assert cls_resp.json()["num_classes"] == 5


def test_protected_routes_require_bearer_token():
    with TestClient(app) as client:
        assert client.get("/api/v1/patients").status_code == 401
        assert client.get("/api/v1/predictions").status_code == 401
        assert client.get("/api/v1/reports").status_code == 401
        assert client.get("/api/v1/auth/admin/users").status_code == 401
