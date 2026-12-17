from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List, Optional

from backend.schemas.agent_contract import AgentOutputContract, utc_now_iso

_HAZARD_KEYWORDS = {
    "battery_thermal": (
        "swollen",
        "bulging",
        "bloated",
        "puffed",
        "hot",
        "overheating",
        "smoke",
        "burning",
        "fire",
        "spark",
        "thermal",
        "smell",
    ),
    "liquid_electrical": (
        "water",
        "liquid",
        "spill",
        "wet",
        "corrosion",
        "short",
        "shock",
    ),
}

_ISSUE_RULES = [
    (
        ("crack", "shatter", "broken glass", "screen", "display", "touch", "black screen", "flicker", "lines"),
        "Display / Digitizer",
        "Visible or reported front glass, display panel, or touch digitizer damage",
        "Display panel, digitizer, or display flex cable fault",
        [
            "Test touch responsiveness across all screen quadrants.",
            "Check for dead pixels, discoloration, or backlight bleed.",
            "Inspect the frame/chassis for bends that could stress a new display.",
        ],
    ),
    (
        ("battery", "drain", "charge", "charging", "won't turn on", "no power", "swollen", "bulging"),
        "Power / Battery",
        "Reported battery degradation, charging failure, or power-delivery issue",
        "Battery cell degradation, charging port fault, or power IC issue",
        [
            "Test with a known-good charger and cable.",
            "Inspect charging port for lint, debris, or bent pins.",
            "Check battery health / cycle count in system settings if device powers on.",
        ],
    ),
    (
        ("hinge", "keyboard", "trackpad", "fan", "loud", "usb", "port", "speaker", "mic", "camera"),
        "Mechanical / Peripheral",
        "Reported mechanical, port, or peripheral component malfunction",
        "Component wear, loose internal ribbon cable, or port damage",
        [
            "Test the affected port or peripheral with a known-good accessory.",
            "Check for physical obstruction or loose fasteners.",
        ],
    ),
]


def _detect_hazards(text: str) -> List[str]:
    lowered = text.lower()
    warnings: List[str] = []
    if any(k in lowered for k in _HAZARD_KEYWORDS["battery_thermal"]):
        warnings.append(
            "HAZARD: Potential swollen battery or thermal/fire risk detected. "
            "Do NOT puncture, compress, or attempt DIY battery removal; consult a qualified technician."
        )
    if any(k in lowered for k in _HAZARD_KEYWORDS["liquid_electrical"]):
        warnings.append(
            "HAZARD: Potential liquid or electrical short risk. Power off immediately, "
            "do not charge, and have a qualified technician inspect internal corrosion."
        )
    return warnings


def run_diagnosis(payload: Dict[str, Any]) -> AgentOutputContract:
    """Vision + text diagnosis agent conforming to AgentOutputContract."""
    analysis_id: str = payload["analysis_id"]
    user_input: Dict[str, Any] = payload.get("user_input") or {}

    device_category = str(user_input.get("device_category", "")).strip()
    brand = str(user_input.get("brand", "")).strip()
    model = str(user_input.get("model", "")).strip()
    symptom_text = str(user_input.get("symptom_text", "")).strip()
    image_path: Optional[str] = user_input.get("image_path")

    missing = [
        f for f, v in (("device_category", device_category), ("symptom_text", symptom_text)) if not v
    ]
    if missing:
        return AgentOutputContract(
            analysis_id=analysis_id,
            agent_name="DiagnosisAgent",
            status="CLARIFICATION_REQUIRED",
            findings={"missing_fields": missing},
            evidence_sources=[],
            assumptions=[],
            confidence_or_uncertainty="Insufficient input to perform diagnosis.",
            warnings=[f"Missing required input fields: {', '.join(missing)}"],
            timestamp=utc_now_iso(),
        )

    lowered = symptom_text.lower()
    visible_damage: List[str] = []
    possible_faults: List[str] = []
    issue_categories: List[str] = []
    required_checks: List[str] = []

    for keywords, category, vis_desc, fault_desc, checks in _ISSUE_RULES:
        if any(k in lowered for k in keywords):
            issue_categories.append(category)
            visible_damage.append(vis_desc)
            possible_faults.append(fault_desc)
            required_checks.extend(checks)

    if not issue_categories:
        issue_categories.append("General / Unclassified")
        visible_damage.append("No specific component keyword matched; relies on general symptom description.")
        possible_faults.append("Unspecified hardware or software fault")
        required_checks.append("Perform a basic power-on, display, and port inspection.")

    # Deduplicate checks while preserving order
    required_checks = list(dict.fromkeys(required_checks))

    hazards = _detect_hazards(symptom_text)
    evidence_sources: List[str] = ["user_symptom_text"]
    image_note = "No image provided; assessment is based solely on text symptoms."
    if image_path:
        evidence_sources.append("user_uploaded_image")
        exists = Path(image_path).exists()
        image_note = (
            f"Image '{image_path}' referenced"
            + (" (file present)." if exists else " (file not found locally; visual state unverified).")
        )

    unconfirmed_internal = [
        "An image and symptom description cannot confirm hidden internal, motherboard, or electrical faults.",
        "Physical opening or diagnostic testing by a technician is required to rule out internal damage.",
    ]

    device_label = " ".join(p for p in (brand, model, device_category) if p)
    memory_context: Dict[str, Any] = payload.get("memory_context") or {}
    prior_patterns: List[str] = list(memory_context.get("device_pattern_memories") or [])
    if prior_patterns:
        evidence_sources.append("hindsight_memory_bank")
        possible_faults.append(f"Historical model pattern recalled: {prior_patterns[0][:140]}")

    confidence = (
        f"Moderate — preliminary triage for {device_label} based on reported symptoms"
        + (" and image reference." if image_path else " (no image provided).")
    )
    if prior_patterns:
        confidence += f" Enriched with {len(prior_patterns)} recalled Hindsight device pattern(s)."

    return AgentOutputContract(
        analysis_id=analysis_id,
        agent_name="DiagnosisAgent",
        status="SUCCESS",
        findings={
            "device_category": device_category,
            "brand": brand or None,
            "model": model or None,
            "issue_categories": issue_categories,
            "visible_damage": visible_damage,
            "possible_faults": possible_faults,
            "unconfirmed_internal_faults": unconfirmed_internal,
            "required_checks": required_checks,
            "hazard_flags": hazards,
        },
        evidence_sources=evidence_sources,
        assumptions=[
            image_note,
            "Visual and text inspection only; internal electrical state is unverified.",
        ],
        confidence_or_uncertainty=confidence,
        warnings=hazards,
        timestamp=utc_now_iso(),
    )
