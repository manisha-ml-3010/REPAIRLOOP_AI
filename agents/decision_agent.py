from __future__ import annotations

from typing import Any, Dict, List, Optional

from backend.schemas.agent_contract import AgentOutputContract, utc_now_iso

try:
    from services.llm_service import generate_explainable_rationale as _llm_rationale_fn
except ImportError:
    _llm_rationale_fn = None  # type: ignore[assignment]


def run_decision(payload: Dict[str, Any]) -> AgentOutputContract:
    """Final synthesis agent combining Diagnosis, Repairability, Resource, and Sustainability."""
    analysis_id: str = payload["analysis_id"]
    diagnosis: Optional[AgentOutputContract] = payload.get("diagnosis_output")
    repairability: Optional[AgentOutputContract] = payload.get("repairability_output")
    resource: Optional[AgentOutputContract] = payload.get("resource_output")
    sustainability: Optional[AgentOutputContract] = payload.get("sustainability_output")

    upstream = {
        "DiagnosisAgent": diagnosis,
        "RepairabilityAgent": repairability,
        "ResourceAgent": resource,
        "SustainabilityAgent": sustainability,
    }

    missing_agents = [name for name, out in upstream.items() if not isinstance(out, AgentOutputContract)]
    incomplete_agents = [
        name for name, out in upstream.items()
        if isinstance(out, AgentOutputContract) and out.status in ("INCOMPLETE", "FAILED", "CLARIFICATION_REQUIRED")
    ]

    safety_warnings: List[str] = []
    for out in upstream.values():
        if isinstance(out, AgentOutputContract):
            safety_warnings.extend(out.warnings)
    safety_warnings = list(dict.fromkeys(safety_warnings))

    diag_findings = diagnosis.findings if isinstance(diagnosis, AgentOutputContract) else {}
    rep_findings = repairability.findings if isinstance(repairability, AgentOutputContract) else {}
    has_hazard = bool(diag_findings.get("hazard_flags"))
    feasibility = str(rep_findings.get("feasibility", "Uncertain"))

    if has_hazard:
        recommended_action = "Professional Inspection / Certified Recycle if Unsalvageable"
        rationale = (
            "A potential battery, thermal, or liquid hazard was flagged. "
            "DIY repair is unsafe; consult a qualified technician before deciding between professional repair and certified e-waste recycling."
        )
    elif "Feasible" in feasibility:
        recommended_action = "Repair"
        rationale = (
            "Reported symptoms indicate a feasible repair that preserves device utility and avoids premature e-waste, "
            "subject to physical inspection and part/cost verification."
        )
    else:
        recommended_action = "Diagnostic Check (Repair vs. Reuse vs. Recycle)"
        rationale = (
            "Current inputs are insufficient to confirm repair feasibility; "
            "a physical diagnostic check is recommended before committing to repair, secondary reuse, or recycling."
        )

    next_steps = [
        "Back up all important data before any repair or recycling handoff.",
        "Verify exact device sub-model/SKU before ordering replacement parts.",
    ]
    if has_hazard:
        next_steps.insert(0, "Power off the device, do not charge it, and take it to a qualified technician.")
    else:
        next_steps.extend(diag_findings.get("required_checks", [])[:2])

    caveats: List[str] = [
        "Visual/text diagnosis cannot confirm hidden internal or motherboard faults.",
    ]
    if incomplete_agents:
        caveats.append(
            f"Upstream agents with incomplete data: {', '.join(incomplete_agents)}. "
            "Cost, part compatibility, or lifecycle metrics may be unavailable."
        )
    if missing_agents:
        caveats.append(f"Missing upstream outputs: {', '.join(missing_agents)}.")

    status = "INCOMPLETE" if missing_agents else "SUCCESS"

    memory_context: Dict[str, Any] = payload.get("memory_context") or {}
    personalization_note = ""
    if memory_context.get("interaction_count", 0) > 0:
        personalization_note = (
            f" Personalized via Hindsight memory ({memory_context.get('personalization_stage')}): "
            f"{memory_context.get('summary', '')}"
        )

    final_rationale = rationale + personalization_note
    llm_model_used: Optional[str] = None
    if _llm_rationale_fn is not None and not payload.get("skip_llm", False):
        prompt = (
            f"Action: {recommended_action}. Feasibility: {feasibility}. "
            f"Hazards: {len(safety_warnings)}. Memory: {memory_context.get('summary', 'none')}. "
            f"Base rationale: {final_rationale}"
        )
        llm_text = _llm_rationale_fn(prompt)
        if llm_text:
            final_rationale = llm_text
            llm_model_used = "groq/openai/gpt-oss-120b (via OmniRouter)"

    return AgentOutputContract(
        analysis_id=analysis_id,
        agent_name="DecisionAgent",
        status=status,
        findings={
            "recommended_action": recommended_action,
            "rationale": final_rationale,
            "llm_model": llm_model_used,
            "alternatives": [
                "Repair: Best for embodied carbon preservation when parts and cost are viable.",
                "Reuse: Repurpose as a stationary/secondary device if core compute works.",
                "Recycle: Use certified e-waste drop-off if repair is unsafe or uneconomical.",
            ],
            "caveats": caveats,
            "next_steps": next_steps,
            "incomplete_upstream_agents": incomplete_agents,
            "memory_personalization": memory_context.get("personalization_stage"),
        },
        evidence_sources=[name for name, out in upstream.items() if isinstance(out, AgentOutputContract)],
        assumptions=[
            "Assumes no hidden motherboard or severe liquid damage unless revealed by physical inspection."
        ],
        confidence_or_uncertainty=(
            "Moderate — synthesized from available agents; some upstream data is incomplete."
            if incomplete_agents
            else "High — all upstream agents completed."
        ),
        warnings=safety_warnings,
        timestamp=utc_now_iso(),
    )
