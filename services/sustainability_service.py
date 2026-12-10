"""Deterministic Repair vs. Reuse vs. Recycle sustainability scenario engine.

Used by:
- ``agents/sustainability_agent.py`` via ``calculate_sustainability_impact(device_category=..., brand=..., model=...)``.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union

from pydantic import BaseModel, Field

from services._schemas import DEFAULT_KB_DIR
from services.retrieval_service import _model_matches, load_devices


class SustainabilityImpactResult(BaseModel):
    """Structured Repair vs. Reuse vs. Recycle LCA scenario output."""

    device_category: Optional[str] = None
    brand: Optional[str] = None
    model: Optional[str] = None
    repair_co2e_saved_kg: Optional[Dict[str, Any]] = None
    device_mass_diverted_kg: Optional[Dict[str, Any]] = None
    scenario_comparison: Dict[str, Any] = Field(default_factory=dict)
    material_recovery_potential: Dict[str, Any] = Field(default_factory=dict)
    confirmed_facts: Dict[str, Any] = Field(default_factory=dict)
    estimates: Dict[str, Any] = Field(default_factory=dict)
    evidence_sources: List[str] = Field(default_factory=list)
    assumptions: List[str] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)
    confidence_or_uncertainty: str = "Estimate"


def _load_benchmarks(kb_dir: Optional[Union[str, Path]] = None) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    base = Path(kb_dir) if kb_dir is not None else DEFAULT_KB_DIR
    bench_path = base / "documents" / "circular_economy_benchmarks.json"
    if not bench_path.exists():
        raise FileNotFoundError(f"Missing benchmark document: {bench_path}")
    data = json.loads(bench_path.read_text(encoding="utf-8"))
    return data.get("device_category_benchmarks", {}), data.get("metadata", {})


def _metric_block(
    value: float,
    units: str,
    method: str,
    source: str,
    assumptions: List[str],
    is_estimate: bool = True,
) -> Dict[str, Any]:
    return {
        "value": value,
        "unit": units,
        "units": units,
        "method": method,
        "source": source,
        "assumptions": assumptions,
        "is_estimate": is_estimate,
    }


def calculate_sustainability_impact(
    device_category: Optional[str] = None,
    brand: Optional[str] = None,
    model: Optional[str] = None,
    has_safety_hazard: bool = False,
    kb_dir: Optional[Union[str, Path]] = None,
) -> Dict[str, Any]:
    """Deterministically compare Repair vs. Reuse vs. Recycle environmental impacts.

    Uses device mass from ``knowledge_base/devices.csv`` when matched, and lifecycle
    benchmarks from ``knowledge_base/documents/circular_economy_benchmarks.json``.
    Every numeric indicator includes explicit ``units``, ``method``, ``source``, and ``assumptions``.

    Args:
        device_category: ``'smartphone'`` or ``'laptop'`` (case-insensitive).
        brand: Optional device brand.
        model: Optional device model name matched against ``knowledge_base/devices.csv``.
        has_safety_hazard: Optional flag indicating battery/thermal/liquid hazard.
        kb_dir: Optional override path to ``knowledge_base/``.

    Returns:
        Structured dictionary compatible with ``SustainabilityAgent`` and ``AgentOutputContract``.
    """
    norm_cat = (device_category or "").strip().lower()
    if norm_cat not in ("smartphone", "laptop"):
        return SustainabilityImpactResult(
            device_category=device_category or None,
            brand=brand or None,
            model=model or None,
            repair_co2e_saved_kg=None,
            device_mass_diverted_kg=None,
            scenario_comparison={},
            material_recovery_potential={},
            confirmed_facts={},
            estimates={},
            evidence_sources=[],
            assumptions=["Supported categories for deterministic LCA benchmarks are 'smartphone' and 'laptop'."],
            warnings=[
                f"Unsupported or missing device_category '{device_category}'; numeric sustainability metrics omitted."
            ],
            confidence_or_uncertainty="Unavailable — missing or unsupported device category.",
        ).model_dump()

    benchmarks, meta = _load_benchmarks(kb_dir)
    cat_bench = benchmarks.get(norm_cat)
    if not cat_bench:
        raise KeyError(f"Benchmark entry for category '{norm_cat}' not found.")

    bench_source = str(meta.get("source", "knowledge_base/documents/circular_economy_benchmarks.json"))
    bench_date = str(meta.get("date_checked", "2026-12-10"))

    devices = load_devices(kb_dir)
    matched_device: Optional[Dict[str, Any]] = None
    model_str = (model or "").strip()
    if model_str:
        for dev in devices:
            if dev.get("category") == norm_cat and _model_matches(model_str, dev.get("model", "")):
                matched_device = dev
                break

    warnings: List[str] = []
    evidence_sources: List[str] = ["knowledge_base/documents/circular_economy_benchmarks.json"]

    if matched_device and matched_device.get("typical_mass_kg") is not None:
        device_mass_kg = float(matched_device["typical_mass_kg"])
        mass_source = f"knowledge_base/devices.csv ({matched_device['source']}, checked {matched_device['date_checked']})"
        mass_method = f"Exact catalog typical_mass_kg lookup for {matched_device['brand']} {matched_device['model']}"
        mass_is_estimate = False
        mass_assumptions = ["Assumes stock device configuration without heavy protective accessories."]
        evidence_sources.append("knowledge_base/devices.csv")
        confirmed_facts: Dict[str, Any] = {
            "matched_device_record": matched_device,
            "typical_mass_kg": _metric_block(
                value=round(device_mass_kg, 3),
                units="kg",
                method=mass_method,
                source=mass_source,
                assumptions=mass_assumptions,
                is_estimate=False,
            ),
        }
    else:
        default_mass_cfg = cat_bench["default_mass_kg"]
        device_mass_kg = float(default_mass_cfg["value"])
        mass_source = str(default_mass_cfg["source"])
        mass_method = str(default_mass_cfg["method"])
        mass_is_estimate = True
        mass_assumptions = list(default_mass_cfg["assumptions"])
        warnings.append(
            f"Device '{model_str or 'unspecified'}' not found in knowledge_base/devices.csv; "
            f"using category-average {norm_cat} mass ({device_mass_kg:.3f} kg)."
        )
        confirmed_facts = {
            "matched_device_record": None,
            "declared_device_category": norm_cat,
            "declared_brand": brand or None,
            "declared_model": model_str or None,
        }

    mfg_cfg = cat_bench["embodied_manufacturing_co2e"]
    rep_overhead_cfg = cat_bench["repair_part_and_process_overhead_co2e"]
    reuse_disp_cfg = cat_bench["reuse_displacement_factor"]
    rec_frac_cfg = cat_bench["recycle_mass_recovery_fraction"]
    rec_credit_cfg = cat_bench["recycle_net_co2e_credit"]

    mfg_co2e = float(mfg_cfg["value"])
    rep_overhead_co2e = float(rep_overhead_cfg["value"])
    reuse_factor = float(reuse_disp_cfg["value"])
    rec_frac = float(rec_frac_cfg["value"])
    rec_credit_co2e = float(rec_credit_cfg["value"])

    # Deterministic scenario metrics
    repair_co2e_avoided = round(max(0.0, mfg_co2e - rep_overhead_co2e), 2)
    reuse_co2e_avoided = round(mfg_co2e * reuse_factor, 2)
    recycle_co2e_avoided = round(rec_credit_co2e, 2)

    repair_mass_diverted = round(device_mass_kg, 3)
    reuse_mass_diverted = round(device_mass_kg, 3)
    recycle_mass_recovered = round(device_mass_kg * rec_frac, 3)

    if has_safety_hazard:
        warnings.append(
            "Battery/thermal/liquid hazard flagged: do NOT reuse or attempt DIY repair; "
            "require professional inspection before choosing repair vs. certified recycling."
        )

    repair_assumptions = [
        *mfg_cfg["assumptions"],
        *rep_overhead_cfg["assumptions"],
        *mass_assumptions,
    ]
    reuse_assumptions = [
        *reuse_disp_cfg["assumptions"],
        *mass_assumptions,
    ]
    recycle_assumptions = [
        *rec_frac_cfg["assumptions"],
        *rec_credit_cfg["assumptions"],
        *mass_assumptions,
    ]

    material_breakdown: List[Dict[str, Any]] = []
    for mat in cat_bench.get("material_recovery_potential", []):
        share_pct = float(mat["typical_share_pct"])
        est_mass_kg = round(device_mass_kg * (share_pct / 100.0), 4)
        material_breakdown.append(
            {
                "material": mat["material"],
                "typical_share_pct": share_pct,
                "estimated_mass_kg": est_mass_kg,
                "units": "kg",
                "recovery_outlook": mat["recovery_outlook"],
                "method": "device_mass_kg * (typical_share_pct / 100)",
                "source": bench_source,
                "assumptions": ["Category-average material composition profile (sample_demo)."],
            }
        )

    repair_scenario = {
        "scenario": "Repair",
        "ewaste_mass_diverted": _metric_block(
            value=repair_mass_diverted,
            units="kg",
            method=f"Full device mass retained in active service ({mass_method})",
            source=mass_source,
            assumptions=mass_assumptions,
            is_estimate=mass_is_estimate,
        ),
        "carbon_footprint_avoided": _metric_block(
            value=repair_co2e_avoided,
            units="kg CO2e",
            method=f"embodied_manufacturing_co2e ({mfg_co2e}) - repair_overhead_co2e ({rep_overhead_co2e})",
            source=f"{bench_source} (checked {bench_date})",
            assumptions=repair_assumptions,
            is_estimate=True,
        ),
        "material_recovery_potential": {
            "summary": "Retains 100% of functional modules in primary use; defers end-of-life material refining.",
            "recoverable_mass_kg": _metric_block(
                value=0.0,
                units="kg",
                method="Materials remain embodied in functional product rather than shredded for scrap.",
                source=bench_source,
                assumptions=repair_assumptions,
                is_estimate=True,
            ),
        },
        "viability_note": (
            "Contingent on qualified technician clearance due to reported hazard."
            if has_safety_hazard
            else "Highest embodied carbon preservation when repair is technically and economically feasible."
        ),
    }

    reuse_scenario = {
        "scenario": "Reuse",
        "ewaste_mass_diverted": _metric_block(
            value=reuse_mass_diverted,
            units="kg",
            method=f"Full device mass retained in secondary role ({mass_method})",
            source=mass_source,
            assumptions=reuse_assumptions,
            is_estimate=mass_is_estimate,
        ),
        "carbon_footprint_avoided": _metric_block(
            value=reuse_co2e_avoided,
            units="kg CO2e",
            method=f"embodied_manufacturing_co2e ({mfg_co2e}) * reuse_displacement_factor ({reuse_factor})",
            source=f"{bench_source} (checked {bench_date})",
            assumptions=reuse_assumptions,
            is_estimate=True,
        ),
        "material_recovery_potential": {
            "summary": "Retains whole-assembly value in a secondary stationary/backup role without new spare parts.",
            "recoverable_mass_kg": _metric_block(
                value=0.0,
                units="kg",
                method="Materials remain embodied in secondary-use device.",
                source=bench_source,
                assumptions=reuse_assumptions,
                is_estimate=True,
            ),
        },
        "viability_note": (
            "Not safe without technician inspection when battery/thermal/liquid hazard exists."
            if has_safety_hazard
            else "Viable if core compute, charging safety, and power remain stable."
        ),
    }

    recycle_scenario = {
        "scenario": "Recycle",
        "ewaste_mass_diverted": _metric_block(
            value=recycle_mass_recovered,
            units="kg",
            method=f"device_mass_kg ({device_mass_kg}) * recycle_mass_recovery_fraction ({rec_frac})",
            source=f"{bench_source} (checked {bench_date})",
            assumptions=recycle_assumptions,
            is_estimate=True,
        ),
        "carbon_footprint_avoided": _metric_block(
            value=recycle_co2e_avoided,
            units="kg CO2e",
            method="Net avoided primary metal extraction/refining emissions minus collection & processing energy",
            source=f"{bench_source} (checked {bench_date})",
            assumptions=recycle_assumptions,
            is_estimate=True,
        ),
        "material_recovery_potential": {
            "summary": f"Estimated {round(rec_frac * 100, 1)}% mass recovery ({recycle_mass_recovered} kg) via certified R2v3/WEEE processing.",
            "recoverable_mass_kg": _metric_block(
                value=recycle_mass_recovered,
                units="kg",
                method=f"device_mass_kg ({device_mass_kg}) * {rec_frac}",
                source=bench_source,
                assumptions=recycle_assumptions,
                is_estimate=True,
            ),
            "material_breakdown": material_breakdown,
        },
        "viability_note": "Recommended when repair is unsafe, parts are unavailable, or device is beyond economical repair.",
    }

    all_assumptions = list(
        dict.fromkeys(
            [
                "All LCA figures are 'sample_demo' category-level benchmark estimates, not ISO 14040 device-specific audits.",
                *repair_assumptions,
                *reuse_assumptions,
                *recycle_assumptions,
            ]
        )
    )

    return SustainabilityImpactResult(
        device_category=norm_cat,
        brand=brand or None,
        model=model_str or None,
        repair_co2e_saved_kg=repair_scenario["carbon_footprint_avoided"],
        device_mass_diverted_kg=repair_scenario["ewaste_mass_diverted"],
        scenario_comparison={
            "repair": repair_scenario,
            "reuse": reuse_scenario,
            "recycle": recycle_scenario,
        },
        material_recovery_potential=recycle_scenario["material_recovery_potential"],
        confirmed_facts=confirmed_facts,
        estimates={
            "repair_co2e_avoided_kg": repair_co2e_avoided,
            "reuse_co2e_avoided_kg": reuse_co2e_avoided,
            "recycle_co2e_avoided_kg": recycle_co2e_avoided,
            "repair_mass_diverted_kg": repair_mass_diverted,
            "recycle_mass_recovered_kg": recycle_mass_recovered,
            "units": {"mass": "kg", "carbon": "kg CO2e"},
        },
        evidence_sources=list(dict.fromkeys(evidence_sources)),
        assumptions=all_assumptions,
        warnings=warnings,
        confidence_or_uncertainty=(
            "Estimate (Demo LCA) — device mass grounded in knowledge_base/devices.csv; "
            "carbon and recovery factors use category-level sample_demo benchmarks."
            if matched_device
            else "Estimate (Demo LCA) — category-average mass and carbon factors used because exact model was not in devices.csv."
        ),
    ).model_dump()
