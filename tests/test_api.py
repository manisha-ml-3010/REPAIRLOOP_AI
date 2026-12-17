"""End-to-end FastAPI API and PDF/QR export tests."""

from __future__ import annotations

import io
from typing import Generator

import pytest
from fastapi.testclient import TestClient
from PIL import Image

from backend.database.connection import init_db
from backend.database.seed import seed_database
from backend.main import app


@pytest.fixture(scope="module")
def api_client() -> Generator[TestClient, None, None]:
    init_db()
    seed_database()
    with TestClient(app) as client:
        yield client


def _png_bytes() -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (24, 24), color=(20, 241, 217)).save(buf, format="PNG")
    return buf.getvalue()


def test_health_endpoint(api_client: TestClient) -> None:
    resp = api_client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


def test_analyze_orchestrates_persists_and_exports_pdf_qr(api_client: TestClient) -> None:
    resp = api_client.post(
        "/api/v1/analyze",
        data={
            "device_category": "smartphone",
            "brand": "Apple",
            "model": "iPhone 13",
            "symptom_description": "Cracked glass and touch intermittently unresponsive",
            "user_id": "pytest-kushal",
        },
        files={"image": ("cracked.png", _png_bytes(), "image/png")},
    )
    assert resp.status_code == 201
    body = resp.json()
    aid = body["analysis_id"]
    assert body["status"] in ("COMPLETE", "PARTIAL")
    assert body["final_recommendation"] in ("REPAIR", "REUSE", "RECYCLE")
    assert "diagnosis" in body["agent_outputs"]
    assert "decision" in body["agent_outputs"]
    assert "memory_context" in body["model_estimates"]

    # Retrieve from SQLite
    get_resp = api_client.get(f"/api/v1/analysis/{aid}")
    assert get_resp.status_code == 200
    assert get_resp.json()["analysis_id"] == aid

    # Export 1-page Technician Intake PDF
    pdf_resp = api_client.get("/api/v1/export/pdf", params={"analysis_id": aid})
    assert pdf_resp.status_code == 200
    assert pdf_resp.headers["content-type"] == "application/pdf"
    assert pdf_resp.content.startswith(b"%PDF")

    # Export QR PNG
    qr_resp = api_client.get("/api/v1/export/qr", params={"analysis_id": aid})
    assert qr_resp.status_code == 200
    assert qr_resp.headers["content-type"] == "image/png"
    assert qr_resp.content.startswith(b"\x89PNG")


def test_resources_endpoints(api_client: TestClient) -> None:
    parts = api_client.get("/api/v1/resources/parts", params={"device_model": "iPhone 13"})
    assert parts.status_code == 200
    assert len(parts.json()["sqlite_results"]) >= 1

    guides = api_client.get("/api/v1/resources/guides", params={"device_model": "ThinkPad T14"})
    assert guides.status_code == 200
    assert len(guides.json()["sqlite_results"]) >= 1
