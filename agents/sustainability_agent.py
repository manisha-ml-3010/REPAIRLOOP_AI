from __future__ import annotations

from typing import Any, Dict, List

from backend.schemas.agent_contract import AgentOutputContract, utc_now_iso

try:
    from services.sustainability_service import calculate_sustainability_impact as _external_sust_fn  # type: ignore
except ImportError:
    _external_sust_fn = None


def run_sustainability(payload: Dict[str, Any]) -> AgentOutputContract:
    """Environmental impact agent conforming to AgentOutputContract."""
    analysis_id: str = payload["analysis_id"]
    user_input: Dict[str, Any] = payload.get("user_input") or {}
    device_category = str(user_input.get("device_category", "")).strip()

    warnings: List[str] = []
    evidence_sources: List[str] = []
    assumptions: List[str] = []

    if _external_sust_fn is not None:
        try:
            metrics = _external_sust_fn(
                device_category=device_category,
                brand=user_input.get("brand"),
                model=user_input.get("model"),
            )
            evidence_sources.append("services/sustainability_service.py")
            assumptions.append("Deterministic lifecycle calculations provided by services/sustainability_service.py.")
            return AgentOutputContract(
                analysis_id=analysis_id,
                agent_name="SustainabilityAgent",
                status="SUCCESS",
                findings=metrics,
                evidence_sources=evidence_sources,
                assumptions=assumptions,
                confidence_or_uncertainty="Estimate — deterministic lifecycle model with explicit units.",
                warnings=warnings,
                timestamp=utc_now_iso(),
            )
        except Exception as exc:
            warnings.append(f"services/sustainability_service.py failed: {exc}")

    warnings.append(
        "services/sustainability_service.py is not available; "
        "numeric CO2e and e-waste mass metrics are omitted rather than invented."
    )
    assumptions.append(
        "Qualitative circular-economy hierarchy applied: Repair > Reuse > Recycle for embodied carbon preservation."
    )

    return AgentOutputContract(
        analysis_id=analysis_id,
        agent_name="SustainabilityAgent",
        status="INCOMPLETE",
        findings={
            "device_category": device_category or None,
            "repair_co2e_saved_kg": None,
            "device_mass_diverted_kg": None,
            "scenario_comparison": {
                "repair": "Highest embodied carbon preservation; extends primary device lifespan.",
                "reuse": "Viable secondary-role option if core compute remains functional.",
                "recycle": "Recovers raw materials via certified e-waste channels when repair/reuse is not viable.",
            },
            "methodology": "Qualitative fallback; awaiting services/sustainability_service.py for deterministic LCA metrics.",
        },
        evidence_sources=evidence_sources or ["circular_economy_hierarchy_qualitative"],
        assumptions=assumptions,
        confidence_or_uncertainty="Unavailable for numeric metrics — sustainability_service.py not present.",
        warnings=warnings,
        timestamp=utc_now_iso(),
    )
