"""FastAPI + Pydantic backend client with clean standalone mock fallbacks."""

from __future__ import annotations

import json
import os
from typing import Any
import requests

from utils.mock_data import MOCK_GUIDES, MOCK_PARTS, build_mock_report
from utils.exporters import generate_local_pdf, generate_local_qr


class RepairLoopAPIClient:
    """HTTP client for RepairLoop FastAPI backend with transparent mock fallbacks."""

    def __init__(self, base_url: str | None = None, timeout: float = 4.0) -> None:
        self.base_url = (base_url or os.getenv("REPAIRLOOP_API_URL", "http://localhost:8000")).rstrip("/")
        self.timeout = timeout
        self.last_used_mock: bool = True
        self.last_error: str | None = None

    def check_health(self) -> bool:
        """Probe backend availability without throwing exceptions."""
        try:
            resp = requests.get(f"{self.base_url}/health", timeout=1.5)
            return resp.status_code < 500
        except requests.RequestException:
            return False

    def submit_analysis(
        self,
        category: str,
        brand_model: str,
        symptoms: str,
        image_bytes: bytes | None,
        image_name: str | None,
        image_meta: dict[str, Any] | None = None,
        clarifications: dict[str, str] | None = None,
    ) -> tuple[dict[str, Any], bool]:
        """
        Call POST /api/v1/analyze.
        Returns `(payload_or_report, used_mock)`.
        """
        files = {}
        if image_bytes is not None:
            files["image"] = (image_name or "device.jpg", image_bytes, "application/octet-stream")
        data = {
            "category": category,
            "brand_model": brand_model,
            "symptoms": symptoms,
            "clarifications": json.dumps(clarifications or {}),
        }
        try:
            resp = requests.post(
                f"{self.base_url}/api/v1/analyze",
                data=data,
                files=files if files else None,
                timeout=self.timeout,
            )
            resp.raise_for_status()
            payload = resp.json()
            self.last_used_mock = False
            self.last_error = None
            return payload, False
        except Exception as exc:
            self.last_used_mock = True
            self.last_error = str(exc)
            mock_report = build_mock_report(
                category=category,
                brand_model=brand_model,
                symptoms=symptoms,
                image_meta=image_meta,
                clarifications=clarifications,
            )
            return mock_report, True

    def get_analysis(self, analysis_id: str, fallback_report: dict[str, Any] | None = None) -> tuple[dict[str, Any], bool]:
        """Call GET /api/v1/analysis/{id} to poll workflow status or retrieve final report."""
        try:
            resp = requests.get(f"{self.base_url}/api/v1/analysis/{analysis_id}", timeout=self.timeout)
            resp.raise_for_status()
            self.last_used_mock = False
            return resp.json(), False
        except Exception:
            self.last_used_mock = True
            return fallback_report or {}, True

    def get_parts(self, query: str = "", category: str = "All", status: str = "All") -> tuple[list[dict[str, Any]], bool]:
        """Call GET /api/v1/resources/parts with local filtered fallback."""
        try:
            params = {"q": query, "category": category, "status": status}
            resp = requests.get(f"{self.base_url}/api/v1/resources/parts", params=params, timeout=self.timeout)
            resp.raise_for_status()
            payload = resp.json()
            items = payload.get("items", payload) if isinstance(payload, dict) else payload
            self.last_used_mock = False
            return items, False
        except Exception:
            self.last_used_mock = True
            results = MOCK_PARTS
            if category != "All":
                results = [p for p in results if p["category"] == category]
            if status != "All":
                results = [p for p in results if p["compatibility_status"] == status]
            if query.strip():
                q = query.strip().lower()
                results = [
                    p
                    for p in results
                    if q in p["name"].lower()
                    or q in p["part_id"].lower()
                    or any(q in m.lower() for m in p["compatible_models"])
                ]
            return results, True

    def get_guides(self, query: str = "", category: str = "All") -> tuple[list[dict[str, Any]], bool]:
        """Call GET /api/v1/resources/guides with local filtered fallback."""
        try:
            params = {"q": query, "category": category}
            resp = requests.get(f"{self.base_url}/api/v1/resources/guides", params=params, timeout=self.timeout)
            resp.raise_for_status()
            payload = resp.json()
            items = payload.get("items", payload) if isinstance(payload, dict) else payload
            self.last_used_mock = False
            return items, False
        except Exception:
            self.last_used_mock = True
            results = MOCK_GUIDES
            if category != "All":
                results = [g for g in results if g["category"] == category]
            if query.strip():
                q = query.strip().lower()
                results = [
                    g
                    for g in results
                    if q in g["title"].lower() or q in g["device_model"].lower()
                ]
            return results, True

    def export_pdf(self, report: dict[str, Any]) -> tuple[bytes, bool]:
        """Call GET /api/v1/export/pdf or synthesize a 1-page technician intake PDF locally."""
        analysis_id = report.get("analysis_id", "")
        try:
            resp = requests.get(
                f"{self.base_url}/api/v1/export/pdf",
                params={"analysis_id": analysis_id},
                timeout=self.timeout,
            )
            resp.raise_for_status()
            return resp.content, False
        except Exception:
            return generate_local_pdf(report), True

    def export_qr(self, report: dict[str, Any]) -> tuple[bytes, bool]:
        """Call GET /api/v1/export/qr or generate a scannable handoff QR PNG locally."""
        analysis_id = report.get("analysis_id", "")
        try:
            resp = requests.get(
                f"{self.base_url}/api/v1/export/qr",
                params={"analysis_id": analysis_id},
                timeout=self.timeout,
            )
            resp.raise_for_status()
            return resp.content, False
        except Exception:
            return generate_local_qr(report), True
