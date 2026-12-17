from __future__ import annotations

from typing import Any, Dict, List, Optional

from backend.schemas.agent_contract import AgentOutputContract, utc_now_iso

try:
    from services.cost_service import estimate_repair_cost as _external_cost_fn  # type: ignore
except ImportError:
    _external_cost_fn = None


def _assess_complexity_and_parts(issue_categories: List[str], has_hazard: bool) -> Dict[str, Any]:
    if has_hazard:
        return {
            "feasibility": "Professional Repair Only",
            "complexity": "High (Safety Hazard)",
            "diy_skill_level": "Not Recommended (Qualified Technician Required)",
            "required_parts": ["Diagnostic inspection & affected power/battery module"],
        }
    joined = " ".join(issue_categories).lower()
    if "display" in joined:
        return {
            "feasibility": "Feasible",
            "complexity": "Moderate",
            "diy_skill_level": "Intermediate",
            "required_parts": ["Display / Digitizer Assembly"],
        }
    if "power" in joined or "battery" in joined:
        return {
            "feasibility": "Feasible",
            "complexity": "Moderate",
            "diy_skill_level": "Intermediate",
            "required_parts": ["Replacement Battery or Charging Port Assembly"],
        }
    if "mechanical" in joined:
        return {
            "feasibility": "Feasible",
            "complexity": "Moderate to High",
            "diy_skill_level": "Intermediate to Advanced",
            "required_parts": ["Affected mechanical/peripheral module"],
        }
    return {
        "feasibility": "Uncertain (Pending Physical Diagnosis)",
        "complexity": "Unknown",
        "diy_skill_level": "Professional Diagnostic Recommended",
        "required_parts": ["To be determined after physical inspection"],
    }


def run_repairability(payload: Dict[str, Any]) -> AgentOutputContract:
    """Technical feasibility and cost-range evaluator conforming to AgentOutputContract."""
    analysis_id: str = payload["analysis_id"]
    user_input: Dict[str, Any] = payload.get("user_input") or {}
    diagnosis_output: Optional[AgentOutputContract] = payload.get("diagnosis_output")

    diag_findings = diagnosis_output.findings if isinstance(diagnosis_output, AgentOutputContract) else {}
    issue_categories: List[str] = diag_findings.get("issue_categories", [])
    hazard_flags: List[str] = diag_findings.get("hazard_flags", [])
    has_hazard = bool(hazard_flags)

    assessment = _assess_complexity_and_parts(issue_categories, has_hazard)
    memory_context: Dict[str, Any] = payload.get("memory_context") or {}
    preferred_skill = memory_context.get("preferred_skill_level")
    if preferred_skill and not has_hazard:
        assessment["user_memory_skill_match"] = preferred_skill

    warnings: List[str] = []
    if has_hazard:
        warnings.append("DIY repair is unsafe due to battery/thermal/liquid hazard; use a qualified technician.")

    evidence_sources: List[str] = ["DiagnosisAgent"]
    assumptions: List[str] = []
    cost_estimate: Optional[Dict[str, Any]] = None
    status = "SUCCESS"

    if _external_cost_fn is not None:
        try:
            cost_estimate = _external_cost_fn(
                device_category=user_input.get("device_category"),
                brand=user_input.get("brand"),
                model=user_input.get("model"),
                issue_categories=issue_categories,
            )
            evidence_sources.append("services/cost_service.py")
            assumptions.append("Cost range retrieved from services/cost_service.py.")
        except Exception as exc:
            warnings.append(f"cost_service lookup failed: {exc}")
            status = "INCOMPLETE"
    else:
        status = "INCOMPLETE"
        warnings.append(
            "services/cost_service.py and knowledge_base/parts.csv are not available; "
            "part cost range is omitted rather than invented."
        )
        assumptions.append("No pricing catalog available; cost estimate requires local parts/cost service.")

    return AgentOutputContract(
        analysis_id=analysis_id,
        agent_name="RepairabilityAgent",
        status=status,
        findings={
            **assessment,
            "estimated_cost_range": cost_estimate,
        },
        evidence_sources=evidence_sources,
        assumptions=assumptions,
        confidence_or_uncertainty=(
            "Moderate — technical feasibility assessed from diagnosis; cost data unavailable."
            if cost_estimate is None
            else "Moderate — feasibility and cost grounded in cost_service."
        ),
        warnings=warnings,
        timestamp=utc_now_iso(),
    )
