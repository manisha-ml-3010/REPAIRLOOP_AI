from __future__ import annotations

import io
from typing import Generator

import pytest
from fastapi.testclient import TestClient
from PIL import Image
from pydantic import ValidationError

from backend.database.connection import init_db
from backend.database.seed import seed_database
from backend.main import app
from backend.schemas.agent_contract import AgentOutputContract, NumericEstimate
from backend.schemas.responses import PartResourceResponse


@pytest.fixture(scope="module")
def client() -> Generator[TestClient, None, None]:
    """Initialize DB, seed sample_demo data, and yield a FastAPI TestClient."""
    init_db()
    seed_database()
    with TestClient(app) as test_client:
        yield test_client


def _make_png_bytes() -> bytes:
    """Generate a valid in-memory PNG image."""
    buf = io.BytesIO()
    img = Image.new("RGB", (16, 16), color=(0, 128, 255))
    img.save(buf, format="PNG")
    return buf.getvalue()


def test_analyze_success_and_persistence(client: TestClient) -> None:
    """POST /api/v1/analyze with a valid PNG persists to SQLite and is retrievable."""
    png_bytes = _make_png_bytes()
    response = client.post(
        "/api/v1/analyze",
        data={
            "device_category": "smartphone",
            "brand": "Apple",
            "model": "iPhone 13",
            "symptom_description": "Cracked OLED display with touch dead zones",
        },
        files={"image": ("screen.png", png_bytes, "image/png")},
    )
    assert response.status_code == 201
    payload = response.json()
    analysis_id = payload["analysis_id"]
    assert payload["confirmed_facts"]["image_uploaded"] is True
    assert payload["confirmed_facts"]["device_category"] == "smartphone"

    get_resp = client.get(f"/api/v1/analysis/{analysis_id}")
    assert get_resp.status_code == 200
    assert get_resp.json()["analysis_id"] == analysis_id


def test_analyze_rejects_unsupported_file_type(client: TestClient) -> None:
    """POST /api/v1/analyze rejects non-image MIME types."""
    response = client.post(
        "/api/v1/analyze",
        data={
            "device_category": "laptop",
            "symptom_description": "Battery not charging",
        },
        files={"image": ("notes.txt", b"plain text", "text/plain")},
    )
    assert response.status_code == 400


def test_analyze_rejects_oversized_image(client: TestClient) -> None:
    """POST /api/v1/analyze rejects images larger than 10 MB."""
    oversized = b"\x89PNG\r\n\x1a\n" + (b"\x00" * (10 * 1024 * 1024 + 1))
    response = client.post(
        "/api/v1/analyze",
        data={
            "device_category": "smartphone",
            "symptom_description": "Swollen battery",
        },
        files={"image": ("huge.png", oversized, "image/png")},
    )
    assert response.status_code == 413


def test_analyze_rejects_corrupted_image(client: TestClient) -> None:
    """POST /api/v1/analyze rejects corrupted image bytes."""
    response = client.post(
        "/api/v1/analyze",
        data={
            "device_category": "smartphone",
            "symptom_description": "Broken charging port",
        },
        files={"image": ("broken.png", b"not-a-real-png", "image/png")},
    )
    assert response.status_code == 400


def test_resources_parts_and_guides(client: TestClient) -> None:
    """GET /api/v1/resources/parts and /guides return seeded sample_demo records."""
    parts_resp = client.get("/api/v1/resources/parts", params={"device_model": "iPhone 13"})
    assert parts_resp.status_code == 200
    parts_data = parts_resp.json()
    assert len(parts_data["sqlite_results"]) >= 1
    assert parts_data["sqlite_results"][0]["source"] == "sample_demo"
    assert "date_checked" in parts_data["sqlite_results"][0]

    guides_resp = client.get("/api/v1/resources/guides", params={"device_model": "ThinkPad T14"})
    assert guides_resp.status_code == 200
    guides_data = guides_resp.json()
    assert len(guides_data["sqlite_results"]) >= 1
    assert "date_checked" in guides_data["sqlite_results"][0]


def test_schema_validation_contracts() -> None:
    """AgentOutputContract, NumericEstimate, and PartResourceResponse enforce required fields."""
    valid_contract = AgentOutputContract(
        analysis_id="rl-test123",
        agent_name="diagnosis_agent",
        status="SUCCESS",
        findings={"issue": "cracked_screen"},
        evidence_sources=["user_image"],
        assumptions=["no_liquid_damage"],
        confidence_or_uncertainty="medium",
        warnings=[],
    )
    assert valid_contract.status == "SUCCESS"

    with pytest.raises(ValidationError):
        NumericEstimate(value=49.99, provenance="sample_demo")  # type: ignore[call-arg]

    with pytest.raises(ValidationError):
        PartResourceResponse(
            part_id=1,
            device_model="iPhone 13",
            part_name="Screen",
            compatibility_status="maybe",  # type: ignore[arg-type]
            source="sample_demo",
            date_checked="2026-12-10",
        )


def test_export_pdf_and_qr_success(client: TestClient) -> None:
    """GET /api/v1/export/pdf and /qr return 404 for unknown IDs and valid PDF/PNG bytes for existing sessions."""
    assert client.get("/api/v1/export/pdf", params={"analysis_id": "rl-missing"}).status_code == 404
    assert client.get("/api/v1/export/qr", params={"analysis_id": "rl-missing"}).status_code == 404

    png_bytes = _make_png_bytes()
    create_resp = client.post(
        "/api/v1/analyze",
        data={"device_category": "laptop", "symptom_description": "Fan noise"},
        files={"image": ("fan.png", png_bytes, "image/png")},
    )
    analysis_id = create_resp.json()["analysis_id"]

    pdf_resp = client.get("/api/v1/export/pdf", params={"analysis_id": analysis_id})
    assert pdf_resp.status_code == 200
    assert pdf_resp.headers["content-type"] == "application/pdf"
    assert pdf_resp.content.startswith(b"%PDF")

    qr_resp = client.get("/api/v1/export/qr", params={"analysis_id": analysis_id})
    assert qr_resp.status_code == 200
    assert qr_resp.headers["content-type"] == "image/png"
    assert qr_resp.content.startswith(b"\x89PNG")
