"""Tests for the doctor dashboard summary endpoint and prediction history filters."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app.core.security import AuthenticatedUser, get_current_user
from app.main import app
from app.models.domain import UserRole
from app.services.supabase_client import get_supabase_client

DOC_A = str(uuid4())
DOC_B = str(uuid4())
ADMIN = str(uuid4())
PAT_A = str(uuid4())
PAT_B = str(uuid4())


def _user(uid: str, role: UserRole, name: str) -> AuthenticatedUser:
    return AuthenticatedUser(
        user_id=uid,
        email=f"{name.lower()}@clinic.test",
        full_name=name,
        role=role,
        is_active=True,
        access_token="tok",
        profile={"id": uid, "role": role.value, "is_active": True, "full_name": name},
    )


class DashboardFakeSupabase:
    """In-memory stub used strictly inside pytest to verify dashboard aggregations & RBAC."""

    def __init__(self) -> None:
        now = datetime.now(timezone.utc)
        self.profiles = [
            {"id": DOC_A, "full_name": "Dr. Alice", "email": "alice@clinic.test", "specialization": "Retina"},
            {"id": DOC_B, "full_name": "Dr. Bob", "email": "bob@clinic.test", "specialization": "General"},
        ]
        self.patients = [
            {"id": PAT_A, "full_name": "Alice Patient", "medical_record_number": "MRN-A1", "assigned_doctor_id": DOC_A},
            {"id": PAT_B, "full_name": "Bob Patient", "medical_record_number": "MRN-B1", "assigned_doctor_id": DOC_B},
        ]
        self.predictions = [
            {
                "id": str(uuid4()),
                "retinal_image_id": str(uuid4()),
                "patient_id": PAT_A,
                "requested_by": DOC_A,
                "predicted_class": 0,
                "predicted_label": "No DR",
                "confidence": 0.95,
                "probabilities": {"0": 0.95},
                "model_version": "resnet50-original-v1",
                "created_at": now.isoformat(),
                "clinical_reviews": [],
            },
            {
                "id": str(uuid4()),
                "retinal_image_id": str(uuid4()),
                "patient_id": PAT_A,
                "requested_by": DOC_A,
                "predicted_class": 3,
                "predicted_label": "Severe NPDR",
                "confidence": 0.78,
                "probabilities": {"3": 0.78},
                "model_version": "resnet50-original-v1",
                "created_at": (now - timedelta(days=2)).isoformat(),
                "clinical_reviews": [{"id": str(uuid4()), "final_grade": 3, "referral_required": True}],
            },
            {
                "id": str(uuid4()),
                "retinal_image_id": str(uuid4()),
                "patient_id": PAT_A,
                "requested_by": DOC_A,
                "predicted_class": 4,
                "predicted_label": "Proliferative DR",
                "confidence": 0.88,
                "probabilities": {"4": 0.88},
                "model_version": "resnet50-original-v1",
                "created_at": (now - timedelta(days=45)).isoformat(),
                "clinical_reviews": [],
            },
            {
                "id": str(uuid4()),
                "retinal_image_id": str(uuid4()),
                "patient_id": PAT_B,
                "requested_by": DOC_B,
                "predicted_class": 4,
                "predicted_label": "Proliferative DR",
                "confidence": 0.91,
                "probabilities": {"4": 0.91},
                "model_version": "resnet50-original-v1",
                "created_at": now.isoformat(),
                "clinical_reviews": [],
            },
        ]
        self.appointments = [
            {
                "id": str(uuid4()),
                "patient_id": PAT_A,
                "doctor_id": DOC_A,
                "prediction_id": None,
                "appointment_date": (now + timedelta(hours=3)).isoformat(),
                "reason": "Upcoming check",
                "status": "scheduled",
            },
            {
                "id": str(uuid4()),
                "patient_id": PAT_A,
                "doctor_id": DOC_A,
                "prediction_id": None,
                "appointment_date": (now - timedelta(hours=4)).isoformat(),
                "reason": "Overdue check",
                "status": "scheduled",
            },
            {
                "id": str(uuid4()),
                "patient_id": PAT_B,
                "doctor_id": DOC_B,
                "prediction_id": None,
                "appointment_date": (now + timedelta(days=1)).isoformat(),
                "reason": "Bob visit",
                "status": "scheduled",
            },
        ]

    def _enrich_prediction(self, r: dict[str, Any]) -> dict[str, Any]:
        out = dict(r)
        out["patients"] = next((p for p in self.patients if p["id"] == r["patient_id"]), None)
        out["retinal_images"] = {"id": r["retinal_image_id"]}
        return out

    def _enrich_appointment(self, r: dict[str, Any]) -> dict[str, Any]:
        out = dict(r)
        out["patients"] = next((p for p in self.patients if p["id"] == r["patient_id"]), None)
        out["profiles"] = next((u for u in self.profiles if u["id"] == r["doctor_id"]), None)
        out["predictions"] = None
        return out

    def _filter(self, table: str, params: dict[str, str] | None) -> list[dict[str, Any]]:
        rows = list(getattr(self, table))
        if params:
            for k, v in params.items():
                if k in ("select", "order", "limit", "offset", "and", "or"):
                    continue
                if v.startswith("eq."):
                    rows = [r for r in rows if str(r.get(k)) == v[3:]]
                elif v.startswith("gte."):
                    bound = int(v[4:])
                    rows = [r for r in rows if int(r.get(k, 0)) >= bound]
            if "and" in params and table == "appointments":
                for c in params["and"].strip("()").split(","):
                    if c.startswith("appointment_date.gte."):
                        bound = datetime.fromisoformat(c[len("appointment_date.gte.") :].replace("Z", "+00:00"))
                        rows = [
                            r
                            for r in rows
                            if datetime.fromisoformat(r["appointment_date"].replace("Z", "+00:00")) >= bound
                        ]
            if "and" in params and table == "predictions":
                for c in params["and"].strip("()").split(","):
                    if c.startswith("created_at.gte."):
                        bound = datetime.fromisoformat(c[len("created_at.gte.") :].replace("Z", "+00:00"))
                        rows = [
                            r
                            for r in rows
                            if datetime.fromisoformat(r["created_at"].replace("Z", "+00:00")) >= bound
                        ]
        if table == "predictions":
            rows = [self._enrich_prediction(r) for r in rows]
        elif table == "appointments":
            rows = [self._enrich_appointment(r) for r in rows]
        return rows

    async def select(self, table: str, params: dict[str, str] | None = None) -> list[dict[str, Any]]:
        rows = self._filter(table, params)
        if params and params.get("order") == "created_at.desc":
            rows.sort(key=lambda r: r.get("created_at", ""), reverse=True)
        if params and params.get("order") == "appointment_date.asc":
            rows.sort(key=lambda r: r.get("appointment_date", ""))
        if params and "offset" in params:
            rows = rows[int(params["offset"]) :]
        if params and "limit" in params:
            rows = rows[: int(params["limit"])]
        return rows

    async def select_with_count(
        self, table: str, params: dict[str, str] | None = None
    ) -> tuple[list[dict[str, Any]], int]:
        total = len(self._filter(table, params))
        return await self.select(table, params), total


@pytest.fixture()
def dash_env():
    db = DashboardFakeSupabase()
    state = {"user": _user(DOC_A, UserRole.DOCTOR, "Alice")}

    async def override_user():
        return state["user"]

    app.dependency_overrides[get_supabase_client] = lambda: db
    app.dependency_overrides[get_current_user] = override_user

    with TestClient(app) as client:
        yield client, db, state

    app.dependency_overrides.clear()


def test_dashboard_summary_requires_auth():
    assert "/api/v1/predictions/dashboard/summary" in app.openapi()["paths"]
    with TestClient(app) as client:
        assert client.get("/api/v1/predictions/dashboard/summary").status_code == 401


def test_dashboard_summary_doctor_isolation_and_ranges(dash_env):
    client, _db, state = dash_env

    # Doctor A sees only their own 1 patient, 3 screenings, 2 high-risk, 1 reviewed, 1 referred
    res = client.get("/api/v1/predictions/dashboard/summary", params={"activity_days": 7})
    assert res.status_code == 200, res.text
    data = res.json()

    assert data["total_patients"] == 1
    assert data["total_screenings"] == 3
    assert data["pending_reviews"] == 2
    assert data["reviewed_cases"] == 1
    assert data["referred_cases"] == 1
    assert data["high_risk_cases"] == 2
    assert data["grade_distribution"] == {"0": 1, "1": 0, "2": 0, "3": 1, "4": 1}
    assert len(data["activity_series"]) == 7
    assert len(data["high_risk_list"]) == 2
    assert all(r["patient_id"] == PAT_A for r in data["recent_screenings"])
    assert data["upcoming_appointments_count"] == 1
    assert data["overdue_appointments_count"] == 1
    assert len(data["upcoming_appointments"]) == 1

    # 30d & 90d activity series lengths
    assert len(client.get("/api/v1/predictions/dashboard/summary?activity_days=30").json()["activity_series"]) == 30
    assert len(client.get("/api/v1/predictions/dashboard/summary?activity_days=90").json()["activity_series"]) == 90
    assert client.get("/api/v1/predictions/dashboard/summary?activity_days=14").status_code == 422

    # Prediction list filters match dashboard KPI links
    high_risk = client.get("/api/v1/predictions?min_class=3").json()
    assert high_risk["total"] == 2
    pending = client.get("/api/v1/predictions?review_status=pending").json()
    assert pending["total"] == 2
    referred = client.get("/api/v1/predictions?review_status=referred").json()
    assert referred["total"] == 1

    # Admin sees all records across both doctors
    state["user"] = _user(ADMIN, UserRole.ADMIN, "Admin")
    admin_data = client.get("/api/v1/predictions/dashboard/summary").json()
    assert admin_data["total_patients"] == 2
    assert admin_data["total_screenings"] == 4
    assert admin_data["high_risk_cases"] == 3
    assert admin_data["upcoming_appointments_count"] == 2


def test_dashboard_summary_handles_empty_dataset(dash_env):
    client, db, _state = dash_env
    db.patients = []
    db.predictions = []
    db.appointments = []

    res = client.get("/api/v1/predictions/dashboard/summary")
    assert res.status_code == 200
    data = res.json()
    assert data["total_patients"] == 0
    assert data["total_screenings"] == 0
    assert data["high_risk_cases"] == 0
    assert data["upcoming_appointments"] == []
    assert sum(p["count"] for p in data["activity_series"]) == 0
