"""Comprehensive unit and API tests for Follow-up & Appointment Management.

Uses an in-memory Supabase stub strictly inside pytest via FastAPI dependency
overrides so tests never mutate a live database.
"""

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

DOC_A_ID = str(uuid4())
DOC_B_ID = str(uuid4())
ADMIN_ID = str(uuid4())
PAT_A_ID = str(uuid4())
PAT_B_ID = str(uuid4())
PRED_A_ID = str(uuid4())
PRED_B_ID = str(uuid4())


def _make_user(user_id: str, role: UserRole, name: str, active: bool = True) -> AuthenticatedUser:
    return AuthenticatedUser(
        user_id=user_id,
        email=f"{name.lower().replace(' ', '.')}@clinic.test",
        full_name=name,
        role=role,
        is_active=active,
        access_token="test-token",
        profile={"id": user_id, "role": role.value, "is_active": active, "full_name": name},
    )


class InMemorySupabase:
    """Minimal PostgREST-compatible in-memory store for testing appointment logic."""

    def __init__(self) -> None:
        self.profiles: list[dict[str, Any]] = [
            {"id": DOC_A_ID, "full_name": "Dr. Alice", "email": "alice@clinic.test", "specialization": "Retina"},
            {"id": DOC_B_ID, "full_name": "Dr. Bob", "email": "bob@clinic.test", "specialization": "Ophthalmology"},
            {"id": ADMIN_ID, "full_name": "Admin User", "email": "admin@clinic.test", "specialization": None},
        ]
        self.patients: list[dict[str, Any]] = [
            {
                "id": PAT_A_ID,
                "full_name": "Patient Alpha",
                "medical_record_number": "MRN-1001",
                "assigned_doctor_id": DOC_A_ID,
                "phone": "555-0101",
                "email": "alpha@example.com",
            },
            {
                "id": PAT_B_ID,
                "full_name": "Patient Beta",
                "medical_record_number": "MRN-2002",
                "assigned_doctor_id": DOC_B_ID,
                "phone": "555-0202",
                "email": "beta@example.com",
            },
        ]
        self.predictions: list[dict[str, Any]] = [
            {
                "id": PRED_A_ID,
                "patient_id": PAT_A_ID,
                "predicted_class": 2,
                "predicted_label": "Moderate NPDR",
                "confidence": 0.84,
                "created_at": datetime.now(timezone.utc).isoformat(),
            },
            {
                "id": PRED_B_ID,
                "patient_id": PAT_B_ID,
                "predicted_class": 0,
                "predicted_label": "No DR",
                "confidence": 0.96,
                "created_at": datetime.now(timezone.utc).isoformat(),
            },
        ]
        self.appointments: list[dict[str, Any]] = []

    def _table(self, name: str) -> list[dict[str, Any]]:
        return getattr(self, name)

    def _enrich_appointment(self, row: dict[str, Any]) -> dict[str, Any]:
        out = dict(row)
        out["patients"] = next((p for p in self.patients if p["id"] == row["patient_id"]), None)
        out["profiles"] = next((u for u in self.profiles if u["id"] == row["doctor_id"]), None)
        out["predictions"] = (
            next((pr for pr in self.predictions if pr["id"] == row["prediction_id"]), None)
            if row.get("prediction_id")
            else None
        )
        return out

    def _filter(self, table: str, params: dict[str, str] | None) -> list[dict[str, Any]]:
        rows = list(self._table(table))
        if not params:
            return rows
        for k, v in params.items():
            if k in ("select", "order", "limit", "offset", "and", "or"):
                continue
            if v.startswith("eq."):
                target = v[3:]
                rows = [r for r in rows if str(r.get(k)) == target]
        if "and" in params and table == "appointments":
            conds = params["and"].strip("()").split(",")
            for c in conds:
                if c.startswith("appointment_date.gte."):
                    bound = datetime.fromisoformat(c[len("appointment_date.gte.") :].replace("Z", "+00:00"))
                    rows = [
                        r
                        for r in rows
                        if datetime.fromisoformat(str(r["appointment_date"]).replace("Z", "+00:00")) >= bound
                    ]
                elif c.startswith("appointment_date.lte."):
                    bound = datetime.fromisoformat(c[len("appointment_date.lte.") :].replace("Z", "+00:00"))
                    rows = [
                        r
                        for r in rows
                        if datetime.fromisoformat(str(r["appointment_date"]).replace("Z", "+00:00")) <= bound
                    ]
        if table == "appointments":
            rows = [self._enrich_appointment(r) for r in rows]
        return rows

    async def select(self, table: str, params: dict[str, str] | None = None) -> list[dict[str, Any]]:
        rows = self._filter(table, params)
        if params and "order" in params and params["order"].startswith("appointment_date."):
            desc = params["order"].endswith(".desc")
            rows.sort(key=lambda r: r.get("appointment_date", ""), reverse=desc)
        if params and "offset" in params:
            rows = rows[int(params["offset"]) :]
        if params and "limit" in params:
            rows = rows[: int(params["limit"])]
        return rows

    async def select_with_count(
        self, table: str, params: dict[str, str] | None = None
    ) -> tuple[list[dict[str, Any]], int]:
        full = self._filter(table, params)
        total = len(full)
        paged = await self.select(table, params)
        return paged, total

    async def insert(self, table: str, payload: dict[str, Any]) -> dict[str, Any]:
        now = datetime.now(timezone.utc).isoformat()
        row = {"id": str(uuid4()), "created_at": now, "updated_at": now, **payload}
        self._table(table).append(row)
        return dict(row)

    async def update(
        self, table: str, filters: dict[str, str], payload: dict[str, Any]
    ) -> list[dict[str, Any]]:
        target_id = filters.get("id", "").removeprefix("eq.")
        updated = []
        for row in self._table(table):
            if str(row.get("id")) == target_id:
                row.update(payload)
                row["updated_at"] = datetime.now(timezone.utc).isoformat()
                updated.append(dict(row))
        return updated

    async def delete(self, table: str, filters: dict[str, str]) -> None:
        target_id = filters.get("id", "").removeprefix("eq.")
        store = self._table(table)
        self_list = [r for r in store if str(r.get("id")) != target_id]
        setattr(self, table, self_list)


@pytest.fixture()
def env():
    db = InMemorySupabase()
    state = {"user": _make_user(DOC_A_ID, UserRole.DOCTOR, "Dr. Alice")}

    async def override_user() -> AuthenticatedUser:
        return state["user"]

    app.dependency_overrides[get_supabase_client] = lambda: db
    app.dependency_overrides[get_current_user] = override_user

    with TestClient(app) as client:
        yield client, db, state

    app.dependency_overrides.clear()


def _future_iso(hours: int = 24) -> str:
    return (datetime.now(timezone.utc) + timedelta(hours=hours)).isoformat()


def _past_iso(hours: int = 24) -> str:
    return (datetime.now(timezone.utc) - timedelta(hours=hours)).isoformat()


def test_routes_registered_and_require_auth():
    paths = set(app.openapi()["paths"].keys())
    assert "/api/v1/appointments" in paths
    assert "/api/v1/appointments/stats/summary" in paths
    assert "/api/v1/appointments/{appointment_id}" in paths
    assert "/api/v1/patients/{patient_id}/appointments" in paths

    with TestClient(app) as client:
        assert client.get("/api/v1/appointments").status_code == 401
        assert client.get("/api/v1/appointments/stats/summary").status_code == 401
        assert client.post("/api/v1/appointments", json={}).status_code == 401
        assert client.get(f"/api/v1/patients/{PAT_A_ID}/appointments").status_code == 401


def test_create_update_reschedule_cancel_delete_lifecycle(env):
    client, _db, _state = env

    # Create with linked prediction belonging to same patient
    create_resp = client.post(
        "/api/v1/appointments",
        json={
            "patient_id": PAT_A_ID,
            "prediction_id": PRED_A_ID,
            "appointment_date": _future_iso(48),
            "reason": "Moderate NPDR Follow-up",
            "notes": "Bring prior OCT scans",
        },
    )
    assert create_resp.status_code == 201, create_resp.text
    appt = create_resp.json()
    appt_id = appt["id"]
    assert appt["doctor_id"] == DOC_A_ID
    assert appt["status"] == "scheduled"
    assert appt["prediction"]["predicted_class"] == 2
    assert appt["patient"]["full_name"] == "Patient Alpha"

    # Fetch single
    get_resp = client.get(f"/api/v1/appointments/{appt_id}")
    assert get_resp.status_code == 200
    assert get_resp.json()["id"] == appt_id

    # Reschedule & update notes
    new_date = _future_iso(72)
    patch_resp = client.patch(
        f"/api/v1/appointments/{appt_id}",
        json={"appointment_date": new_date, "notes": "Rescheduled by clinic"},
    )
    assert patch_resp.status_code == 200
    assert patch_resp.json()["notes"] == "Rescheduled by clinic"

    # Mark completed
    done_resp = client.patch(f"/api/v1/appointments/{appt_id}", json={"status": "completed"})
    assert done_resp.status_code == 200
    assert done_resp.json()["status"] == "completed"

    # Patient history endpoint
    hist_resp = client.get(f"/api/v1/patients/{PAT_A_ID}/appointments")
    assert hist_resp.status_code == 200
    assert len(hist_resp.json()) == 1
    assert hist_resp.json()[0]["id"] == appt_id

    # Delete
    del_resp = client.delete(f"/api/v1/appointments/{appt_id}")
    assert del_resp.status_code == 200
    assert client.get(f"/api/v1/appointments/{appt_id}").status_code == 404


def test_validation_and_anti_spoofing_rules(env):
    client, _db, state = env

    # Reject past date
    r_past = client.post(
        "/api/v1/appointments",
        json={
            "patient_id": PAT_A_ID,
            "appointment_date": _past_iso(2),
            "reason": "Past visit",
        },
    )
    assert r_past.status_code == 422

    # Reject naive timestamp (no timezone)
    r_naive = client.post(
        "/api/v1/appointments",
        json={
            "patient_id": PAT_A_ID,
            "appointment_date": "2030-01-10T10:00:00",
            "reason": "No TZ",
        },
    )
    assert r_naive.status_code == 422

    # Reject spoofed doctor_id on create
    r_spoof = client.post(
        "/api/v1/appointments",
        json={
            "patient_id": PAT_A_ID,
            "doctor_id": DOC_B_ID,
            "appointment_date": _future_iso(12),
            "reason": "Attempt spoof",
        },
    )
    assert r_spoof.status_code == 422

    # Reject scheduling for another doctor's patient
    r_unassigned = client.post(
        "/api/v1/appointments",
        json={
            "patient_id": PAT_B_ID,
            "appointment_date": _future_iso(12),
            "reason": "Unauthorized patient",
        },
    )
    assert r_unassigned.status_code == 403

    # Reject prediction from a different patient
    r_mismatch = client.post(
        "/api/v1/appointments",
        json={
            "patient_id": PAT_A_ID,
            "prediction_id": PRED_B_ID,
            "appointment_date": _future_iso(12),
            "reason": "Mismatched prediction",
        },
    )
    assert r_mismatch.status_code == 400

    # Reject admin creating an appointment (only active doctors can create)
    state["user"] = _make_user(ADMIN_ID, UserRole.ADMIN, "Admin")
    r_admin_create = client.post(
        "/api/v1/appointments",
        json={
            "patient_id": PAT_A_ID,
            "appointment_date": _future_iso(12),
            "reason": "Admin attempt",
        },
    )
    assert r_admin_create.status_code == 403

    # Reject inactive doctor creating an appointment
    state["user"] = _make_user(DOC_A_ID, UserRole.DOCTOR, "Dr. Alice", active=False)
    r_inactive = client.post(
        "/api/v1/appointments",
        json={
            "patient_id": PAT_A_ID,
            "appointment_date": _future_iso(12),
            "reason": "Inactive doctor",
        },
    )
    assert r_inactive.status_code == 403


def test_doctor_isolation_and_admin_oversight(env):
    client, db, state = env

    # Doc A creates appointment for Patient A
    created = client.post(
        "/api/v1/appointments",
        json={
            "patient_id": PAT_A_ID,
            "appointment_date": _future_iso(30),
            "reason": "Retinal exam",
        },
    ).json()
    appt_id = created["id"]

    # Doc A cannot change doctor_id on PATCH
    r_tamper = client.patch(f"/api/v1/appointments/{appt_id}", json={"doctor_id": DOC_B_ID})
    assert r_tamper.status_code == 422

    # Switch to Doc B — must NOT see or mutate Doc A's appointment or patient appointments
    state["user"] = _make_user(DOC_B_ID, UserRole.DOCTOR, "Dr. Bob")
    assert client.get(f"/api/v1/appointments/{appt_id}").status_code == 403
    assert client.patch(f"/api/v1/appointments/{appt_id}", json={"status": "cancelled"}).status_code == 403
    assert client.delete(f"/api/v1/appointments/{appt_id}").status_code == 403
    assert client.get("/api/v1/appointments").json()["total"] == 0
    assert client.get(f"/api/v1/patients/{PAT_A_ID}/appointments").status_code == 403

    # Admin can oversee all appointments
    state["user"] = _make_user(ADMIN_ID, UserRole.ADMIN, "Admin")
    assert client.get("/api/v1/appointments").json()["total"] == 1
    assert client.get(f"/api/v1/appointments/{appt_id}").status_code == 200
    assert client.get(f"/api/v1/patients/{PAT_A_ID}/appointments").status_code == 200

    # Add an overdue scheduled appointment + completed + cancelled + missed for stats test
    db.appointments.extend(
        [
            {
                "id": str(uuid4()),
                "patient_id": PAT_A_ID,
                "doctor_id": DOC_A_ID,
                "prediction_id": None,
                "appointment_date": _past_iso(3),
                "reason": "Overdue check",
                "notes": None,
                "status": "scheduled",
            },
            {
                "id": str(uuid4()),
                "patient_id": PAT_A_ID,
                "doctor_id": DOC_A_ID,
                "prediction_id": None,
                "appointment_date": _past_iso(48),
                "reason": "Done visit",
                "notes": None,
                "status": "completed",
            },
            {
                "id": str(uuid4()),
                "patient_id": PAT_B_ID,
                "doctor_id": DOC_B_ID,
                "prediction_id": None,
                "appointment_date": _future_iso(10),
                "reason": "Cancelled visit",
                "notes": None,
                "status": "cancelled",
            },
            {
                "id": str(uuid4()),
                "patient_id": PAT_B_ID,
                "doctor_id": DOC_B_ID,
                "prediction_id": None,
                "appointment_date": _past_iso(72),
                "reason": "Missed visit",
                "notes": None,
                "status": "missed",
            },
        ]
    )

    stats = client.get("/api/v1/appointments/stats/summary").json()
    assert stats["total"] == 5
    assert stats["scheduled"] == 2
    assert stats["overdue"] == 1
    assert stats["upcoming"] == 1
    assert stats["completed"] == 1
    assert stats["cancelled"] == 1
    assert stats["missed"] == 1

    # Search filter works across patient name / reason
    search_resp = client.get("/api/v1/appointments", params={"search": "beta"}).json()
    assert search_resp["total"] == 2
    status_resp = client.get("/api/v1/appointments", params={"status": "missed"}).json()
    assert status_resp["total"] == 1
