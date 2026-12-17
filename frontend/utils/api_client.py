"""FastAPI + Pydantic backend client with clean standalone mock + Hindsight fallbacks."""

from __future__ import annotations

import os
import pathlib
import sys
from typing import Any
import requests

_REPO_ROOT = str(pathlib.Path(__file__).resolve().parents[2])
if _REPO_ROOT not in sys.path:
    sys.path.append(_REPO_ROOT)

from utils.mock_data import MOCK_GUIDES, MOCK_PARTS, build_mock_report
from utils.exporters import generate_local_pdf, generate_local_qr

try:
    from services.memory_service import recall_user_and_device_memory
except ImportError:
    recall_user_and_device_memory = None  # type: ignore[assignment]


def _split_brand_model(brand_model: str) -> tuple[str, str]:
    cleaned = brand_model.strip()
    if not cleaned:
        return "", ""
    parts = cleaned.split(maxsplit=1)
    return (parts[0], parts[1]) if len(parts) == 2 else (parts[0], "")


def _normalize_backend_response(
    payload: dict[str, Any],
    category: str,
    brand_model: str,
    symptoms: str,
    image_meta: dict[str, Any] | None = None,
    clarifications: dict[str, str] | None = None,
) -> dict[str, Any]:
    """Adapt backend AnalysisResponse into the full Streamlit dashboard schema."""
    fallback = build_mock_report(
        category=category,
        brand_model=brand_model,
        symptoms=symptoms,
        image_meta=image_meta,
        clarifications=clarifications,
    )
    agents = payload.get("agent_outputs") or {}
    diag = (agents.get("diagnosis") or {}).get("findings", {}) if isinstance(agents.get("diagnosis"), dict) else {}
    rep = (agents.get("repairability") or {}).get("findings", {}) if isinstance(agents.get("repairability"), dict) else {}
    dec = (agents.get("decision") or {}).get("findings", {}) if isinstance(agents.get("decision"), dict) else {}
    estimates = payload.get("model_estimates") or {}

    warnings = payload.get("warnings") or []
    hazard_alerts = fallback["hazard_alerts"]
    if warnings and not hazard_alerts:
        hazard_alerts = [
            {
                "severity": "critical" if "HAZARD" in w.upper() or "BATTERY" in w.upper() else "warning",
                "title": "Safety & Uncertainty Alert",
                "prohibition": w,
                "guidance": "Defer to a qualified technician before opening the chassis.",
            }
            for w in warnings
        ]

    cost_range = rep.get("estimated_cost_range") or {}
    cost_label = fallback["repair_option"]["cost_label"]
    if isinstance(cost_range, dict) and cost_range.get("min_usd") is not None:
        cost_label = f"${cost_range['min_usd']:.0f}–${cost_range['max_usd']:.0f} USD (estimate)"

    unconfirmed = [
        {"category": f, "confidence": "Unconfirmed", "uncertainty_note": "Requires physical bench check."}
        for f in diag.get("possible_faults", [])
    ] or fallback["unconfirmed_faults"]

    return {
        **fallback,
        "analysis_id": payload.get("analysis_id", fallback["analysis_id"]),
        "status": payload.get("status", "COMPLETED"),
        "created_at": payload.get("created_at", fallback["created_at"]),
        "recommended_action": dec.get("recommended_action") or payload.get("final_recommendation", fallback["recommended_action"]),
        "visible_observations": diag.get("visible_damage") or fallback["visible_observations"],
        "unconfirmed_faults": unconfirmed,
        "recommended_checks": diag.get("required_checks") or fallback["recommended_checks"],
        "hazard_alerts": hazard_alerts,
        "next_steps": dec.get("next_steps") or fallback["next_steps"],
        "repair_option": {
            **fallback["repair_option"],
            "skill_level": rep.get("diy_skill_level") or fallback["repair_option"]["skill_level"],
            "cost_label": cost_label,
        },
        "memory_context": estimates.get("memory_context"),
        "agent_outputs": agents,
        "needs_clarification": payload.get("final_recommendation") == "CLARIFICATION_REQUIRED" or fallback["needs_clarification"],
    }


class RepairLoopAPIClient:
    """HTTP client for RepairLoop FastAPI backend with transparent mock fallbacks."""

    def __init__(self, base_url: str | None = None, timeout: float = 8.0) -> None:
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
        user_id: str = "guest",
    ) -> tuple[dict[str, Any], bool]:
        """
        Call POST /api/v1/analyze.
        Returns `(normalized_report, used_mock)`.
        """
        backend_cat = "laptop" if "laptop" in category.lower() else "smartphone"
        brand, model = _split_brand_model(brand_model)
        if clarifications and clarifications.get("confirmed_model"):
            brand, model = _split_brand_model(clarifications["confirmed_model"])

        files = {}
        if image_bytes is not None:
            mime = "image/png" if (image_name or "").lower().endswith(".png") else "image/jpeg"
            files["image"] = (image_name or "device.jpg", image_bytes, mime)

        data = {
            "device_category": backend_cat,
            "brand": brand,
            "model": model,
            "symptom_description": symptoms,
            "user_id": user_id,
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
            return (
                _normalize_backend_response(
                    payload, category, brand_model, symptoms, image_meta, clarifications
                ),
                False,
            )
        except Exception as exc:
            self.last_used_mock = True
            self.last_error = str(exc)
            effective_model = f"{brand} {model}".strip() or brand_model or "unknown-device"
            memory_ctx = None
            if recall_user_and_device_memory is not None:
                try:
                    memory_ctx = recall_user_and_device_memory(
                        user_id=user_id,
                        device_model=effective_model,
                        symptom_text=symptoms,
                    )
                except Exception:
                    memory_ctx = None
            mock_report = build_mock_report(
                category=category,
                brand_model=brand_model,
                symptoms=symptoms,
                image_meta=image_meta,
                clarifications=clarifications,
            )
            if memory_ctx is not None:
                mock_report["memory_context"] = memory_ctx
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
            params: dict[str, str] = {}
            if query.strip():
                params["q"] = query.strip()
            if status != "All":
                params["compatibility_status"] = status
            resp = requests.get(f"{self.base_url}/api/v1/resources/parts", params=params, timeout=self.timeout)
            resp.raise_for_status()
            payload = resp.json()
            items = payload.get("sqlite_results") or payload.get("items") or []
            if items and isinstance(items[0], dict) and "part_name" in items[0]:
                # Normalize to frontend card fields
                normalized = []
                for p in items:
                    price_obj = p.get("price") or {}
                    val = float(price_obj.get("value", 0)) if isinstance(price_obj, dict) else 0.0
                    normalized.append(
                        {
                            "part_id": str(p.get("part_id", "N/A")),
                            "name": p.get("part_name", "Part"),
                            "category": p.get("category") or "Devices",
                            "compatible_models": [p.get("device_model", "Unknown")],
                            "compatibility_status": p.get("compatibility_status", "unknown"),
                            "supplier": p.get("supplier") or "Verified Catalog",
                            "cost_min_usd": max(0.0, val * 0.85),
                            "cost_max_usd": max(0.0, val * 1.15),
                            "availability": "In Catalog",
                            "source": p.get("source", "sqlite"),
                            "date_checked": p.get("date_checked", ""),
                        }
                    )
                self.last_used_mock = False
                return normalized, False
            raise ValueError("Empty sqlite_results")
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
            params: dict[str, str] = {}
            if query.strip():
                params["q"] = query.strip()
            resp = requests.get(f"{self.base_url}/api/v1/resources/guides", params=params, timeout=self.timeout)
            resp.raise_for_status()
            payload = resp.json()
            items = payload.get("sqlite_results") or payload.get("items") or []
            if items and isinstance(items[0], dict) and "procedure_summary" in items[0]:
                normalized = [
                    {
                        "guide_id": str(g.get("guide_id", "N/A")),
                        "title": g.get("issue", "Repair Guide"),
                        "device_model": g.get("device_model", "Unknown"),
                        "category": g.get("category") or "Devices",
                        "summary": g.get("procedure_summary", ""),
                        "source_url": g.get("source_url") or "#",
                        "date_checked": g.get("date_checked", ""),
                    }
                    for g in items
                ]
                self.last_used_mock = False
                return normalized, False
            raise ValueError("Empty sqlite_results")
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
