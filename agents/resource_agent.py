from __future__ import annotations

from typing import Any, Dict, List, Optional

from backend.schemas.agent_contract import AgentOutputContract, utc_now_iso
from backend.services.local_retrieval import query_repair_guides

try:
    from services.retrieval_service import retrieve_resources as _external_retrieve_fn  # type: ignore
except ImportError:
    _external_retrieve_fn = None

_VALID_COMPATIBILITY = ("verified", "likely", "unknown", "incompatible")


def _normalize_compatibility(value: Optional[str]) -> str:
    if value and value.lower() in _VALID_COMPATIBILITY:
        return value.lower()
    return "unknown"


def run_resource(payload: Dict[str, Any]) -> AgentOutputContract:
    """Resource discovery agent conforming to AgentOutputContract."""
    analysis_id: str = payload["analysis_id"]
    user_input: Dict[str, Any] = payload.get("user_input") or {}
    diagnosis_output: Optional[AgentOutputContract] = payload.get("diagnosis_output")

    brand = str(user_input.get("brand", "")).strip()
    model = str(user_input.get("model", "")).strip()
    device_category = str(user_input.get("device_category", "")).strip()
    symptom_text = str(user_input.get("symptom_text", "")).strip()

    query_text = " ".join(p for p in (brand, model, device_category, symptom_text) if p).strip()

    warnings: List[str] = []
    evidence_sources: List[str] = []
    assumptions: List[str] = []
    repair_guides: List[Dict[str, Any]] = []
    compatible_parts: List[Dict[str, Any]] = []
    service_options: List[Dict[str, Any]] = []
    recycling_options: List[Dict[str, Any]] = [
        {
            "name": "Certified E-Waste Drop-Off / Manufacturer Take-Back",
            "verification_status": "general_guidance",
        }
    ]

    if _external_retrieve_fn is not None:
        try:
            ext = _external_retrieve_fn(query_text=query_text, user_input=user_input)
            repair_guides = ext.get("repair_guides", [])
            compatible_parts = [
                {**p, "compatibility_status": _normalize_compatibility(p.get("compatibility_status"))}
                for p in ext.get("compatible_parts", [])
            ]
            service_options = ext.get("service_options", [])
            if ext.get("recycling_options"):
                recycling_options = ext["recycling_options"]
            evidence_sources.append("services/retrieval_service.py")
        except Exception as exc:
            warnings.append(f"services/retrieval_service.py failed: {exc}")

    # Fallback / supplement with local_retrieval.py for repair guides
    if not repair_guides and query_text:
        guides, guide_warnings = query_repair_guides(query_text, top_k=3)
        warnings.extend(guide_warnings)
        if guides:
            repair_guides = guides
            evidence_sources.append("backend/services/local_retrieval.py")

    if not compatible_parts:
        warnings.append(
            "knowledge_base/parts.csv and services/retrieval_service.py are unavailable; "
            "part compatibility cannot be verified and is marked 'unknown'."
        )
        assumptions.append("Part compatibility is 'unknown' until matched against knowledge_base/parts.csv.")
        diag_findings = diagnosis_output.findings if isinstance(diagnosis_output, AgentOutputContract) else {}
        for fault in diag_findings.get("possible_faults", []):
            compatible_parts.append(
                {
                    "part_name": f"Component for: {fault}",
                    "compatibility_status": "unknown",
                }
            )

    if not service_options:
        service_options.append(
            {
                "option": "Local authorized or independent electronics repair shop",
                "verification_status": "general_guidance",
            }
        )

    status = "SUCCESS" if (repair_guides and _external_retrieve_fn is not None) else "INCOMPLETE"

    return AgentOutputContract(
        analysis_id=analysis_id,
        agent_name="ResourceAgent",
        status=status,
        findings={
            "repair_guides": repair_guides,
            "compatible_parts": compatible_parts,
            "service_options": service_options,
            "recycling_options": recycling_options,
        },
        evidence_sources=evidence_sources or ["general_circular_electronics_guidance"],
        assumptions=assumptions or ["Guide and part matches require exact sub-model/SKU verification."],
        confidence_or_uncertainty=(
            "Moderate — local repair guides retrieved; parts catalog unavailable."
            if status == "INCOMPLETE"
            else "High — grounded in retrieval_service and knowledge_base."
        ),
        warnings=warnings,
        timestamp=utc_now_iso(),
    )
