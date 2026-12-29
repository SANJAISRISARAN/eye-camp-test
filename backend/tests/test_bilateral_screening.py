"""Tests for bilateral (OD + OS) diabetic retinopathy screening sessions & endpoints."""

from __future__ import annotations

import io
from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from PIL import Image, ImageDraw

from app.core.security import AuthenticatedUser, get_current_user
from app.main import app
from app.models.domain import UserRole
from app.services.supabase_client import get_supabase_client

DOC_A = str(uuid4())
DOC_B = str(uuid4())
PAT_A = str(uuid4())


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


def _fundus_bytes(fill=(165, 82, 42)) -> bytes:
    img = Image.new("RGB", (320, 320), (0, 0, 0))
    d = ImageDraw.Draw(img)
    d.ellipse([30, 30, 290, 290], fill=fill)
    d.ellipse([180, 130, 225, 175], fill=(225, 195, 140))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


class BilateralFakeSupabase:
    def __init__(self) -> None:
        self.patients = [
            {
                "id": PAT_A,
                "full_name": "Patient Bilateral",
                "medical_record_number": "MRN-BIL-1",
                "assigned_doctor_id": DOC_A,
            }
        ]
        self.screening_sessions: list[dict[str, Any]] = []
        self.eye_screenings: list[dict[str, Any]] = []
        self.retinal_images: list[dict[str, Any]] = []
        self.predictions: list[dict[str, Any]] = []

    def _filter(self, table: str, params: dict[str, str] | None) -> list[dict[str, Any]]:
        rows = list(getattr(self, table))
        if params:
            for k, v in params.items():
                if k in ("select", "order", "limit", "offset"):
                    continue
                if v.startswith("eq."):
                    rows = [r for r in rows if str(r.get(k)) == v[3:]]
        return rows

    async def select(self, table: str, params: dict[str, str] | None = None) -> list[dict[str, Any]]:
        rows = self._filter(table, params)
        if params and "limit" in params:
            rows = rows[: int(params["limit"])]
        return rows

    async def insert(self, table: str, payload: dict[str, Any]) -> dict[str, Any]:
        row = {
            "id": str(uuid4()),
            "created_at": datetime.now(timezone.utc).isoformat(),
            **payload,
        }
        getattr(self, table).append(row)
        return dict(row)

    async def update(
        self, table: str, filters: dict[str, str], payload: dict[str, Any]
    ) -> list[dict[str, Any]]:
        tid = filters.get("id", "").removeprefix("eq.")
        out = []
        for row in getattr(self, table):
            if str(row.get("id")) == tid:
                row.update(payload)
                out.append(dict(row))
        return out

    async def upload_file(self, bucket: str, object_path: str, data: bytes, content_type: str, upsert: bool = False) -> str:
        return object_path

    async def create_signed_url(self, bucket: str, object_path: str, expires_in: int = 3600) -> str:
        return f"https://storage.test/{bucket}/{object_path}"


@pytest.fixture()
def bil_env():
    db = BilateralFakeSupabase()
    state = {"user": _user(DOC_A, UserRole.DOCTOR, "Alice")}

    async def override_user():
        return state["user"]

    app.dependency_overrides[get_supabase_client] = lambda: db
    app.dependency_overrides[get_current_user] = override_user

    with TestClient(app) as client:
        yield client, db, state

    app.dependency_overrides.clear()


def test_bilateral_routes_registered_and_protected():
    paths = set(app.openapi()["paths"].keys())
    assert "/api/v1/screening/sessions" in paths
    assert "/api/v1/screening/{screening_id}/right-eye" in paths
    assert "/api/v1/screening/{screening_id}/left-eye" in paths
    assert "/api/v1/screening/{screening_id}/bilateral-results" in paths

    with TestClient(app) as client:
        assert client.post("/api/v1/screening/sessions", json={"patient_id": PAT_A}).status_code == 401
        assert client.get(f"/api/v1/screening/{uuid4()}/bilateral-results").status_code == 401


def test_bilateral_single_then_both_eyes_and_isolation(bil_env):
    client, db, state = bil_env

    # 1. Create bilateral session -> both eyes start NOT_SCREENED (never No DR!)
    s_resp = client.post("/api/v1/screening/sessions", json={"patient_id": PAT_A, "notes": "Bilateral test"})
    assert s_resp.status_code == 201, s_resp.text
    sess = s_resp.json()
    sid = sess["id"]
    assert sess["right_eye"]["screening_status"] == "NOT_SCREENED"
    assert sess["right_eye"]["predicted_class"] is None
    assert sess["left_eye"]["screening_status"] == "NOT_SCREENED"
    assert sess["left_eye"]["predicted_class"] is None
    assert sess["bilateral_summary"]["is_complete"] is False
    assert sess["bilateral_summary"]["overall_status"] == "not_started"

    # 2. Analyze Right Eye (OD) only -> Left Eye remains NOT_SCREENED
    od_resp = client.post(
        f"/api/v1/screening/{sid}/right-eye",
        files={"file": ("od.png", _fundus_bytes(), "image/png")},
    )
    assert od_resp.status_code == 200, od_resp.text
    od = od_resp.json()
    assert od["eye_side"] == "OD"
    assert od["screening_status"] == "COMPLETED"
    assert len(od["all_classes"]) == 5
    assert 0 <= od["predicted_class"] <= 4

    mid_res = client.get(f"/api/v1/screening/{sid}/bilateral-results").json()
    assert mid_res["right_eye"]["screening_status"] == "COMPLETED"
    assert mid_res["left_eye"]["screening_status"] == "NOT_SCREENED"
    assert mid_res["left_eye"]["predicted_class"] is None
    assert mid_res["bilateral_summary"]["is_complete"] is False
    assert mid_res["bilateral_summary"]["overall_status"] == "incomplete"

    # 3. Retake Right Eye -> does NOT create duplicate OD row
    od_retake = client.post(
        f"/api/v1/screening/{sid}/right-eye",
        files={"file": ("od_retake.png", _fundus_bytes((175, 90, 45)), "image/png")},
    )
    assert od_retake.status_code == 200
    assert len([r for r in db.eye_screenings if r["screening_id"] == sid and r["eye_side"] == "OD"]) == 1

    # 4. Invalid image rejected cleanly
    bad_resp = client.post(
        f"/api/v1/screening/{sid}/left-eye",
        files={"file": ("bad.png", b"not an image", "image/png")},
    )
    assert bad_resp.status_code == 400

    # 5. Analyze Left Eye (OS) -> session becomes complete bilateral
    os_resp = client.post(
        f"/api/v1/screening/{sid}/left-eye",
        files={"file": ("os.png", _fundus_bytes(), "image/png")},
    )
    assert os_resp.status_code == 200, os_resp.text
    full_res = client.get(f"/api/v1/screening/{sid}/bilateral-results").json()
    assert full_res["bilateral_summary"]["is_complete"] is True
    assert full_res["bilateral_summary"]["completed_eyes_count"] == 2
    assert full_res["bilateral_summary"]["overall_status"] == "completed"
    assert full_res["right_eye"]["prediction_id"] != full_res["left_eye"]["prediction_id"]

    # 6. Doctor isolation: Doc B cannot view or upload to Doc A's session
    state["user"] = _user(DOC_B, UserRole.DOCTOR, "Bob")
    assert client.get(f"/api/v1/screening/{sid}/bilateral-results").status_code == 403
    assert client.post(
        f"/api/v1/screening/{sid}/right-eye",
        files={"file": ("od.png", _fundus_bytes(), "image/png")},
    ).status_code == 403
