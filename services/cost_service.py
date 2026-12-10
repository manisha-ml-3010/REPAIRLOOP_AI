"""Deterministic repair pricing and regional labor-rate estimation service.

Used by:
- ``agents/repairability_agent.py`` via ``estimate_repair_cost(device_category=..., brand=..., model=..., issue_categories=...)``.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union

from pydantic import BaseModel, Field

from services._schemas import DEFAULT_KB_DIR
from services.retrieval_service import _model_matches, load_parts

_ISSUE_BUCKET_KEYWORDS = {
    "display": ("display", "screen", "oled", "amoled", "lcd", "digitizer", "glass", "touch"),
    "battery": ("battery", "power", "charge", "charging", "port", "usb", "lightning", "wh"),
    "mechanical": ("keyboard", "hinge", "trackpad", "fan", "palmrest", "mechanical", "peripheral", "speaker", "mic"),
}


class RepairCostEstimate(BaseModel):
    """Structured repair cost estimate aligned with AgentOutputContract."""

    min_cost: Optional[float] = None
    max_cost: Optional[float] = None
    currency: str = "USD"
    region: str = "US"
    part_cost_range: Optional[Dict[str, Any]] = None
    labor_cost_range: Optional[Dict[str, Any]] = None
    part_availability_status: str = "unknown"
    compatibility_status: str = "unknown"
    matched_parts: List[Dict[str, Any]] = Field(default_factory=list)
    source: str = "knowledge_base/parts.csv + knowledge_base/documents/circular_economy_benchmarks.json"
    date_checked: str = "2026-12-10"
    confirmed_facts: Dict[str, Any] = Field(default_factory=dict)
    estimates: Dict[str, Any] = Field(default_factory=dict)
    evidence_sources: List[str] = Field(default_factory=list)
    assumptions: List[str] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)
    confidence_or_uncertainty: str = "Moderate"


def _load_labor_rules(kb_dir: Optional[Union[str, Path]] = None) -> Tuple[Dict[str, Any], str]:
    base = Path(kb_dir) if kb_dir is not None else DEFAULT_KB_DIR
    bench_path = base / "documents" / "circular_economy_benchmarks.json"
    if not bench_path.exists():
        return {}, ""
    data = json.loads(bench_path.read_text(encoding="utf-8"))
    meta = data.get("metadata", {})
    return data.get("regional_labor_rules", {}), str(meta.get("date_checked", "2026-12-10"))


def _map_issue_buckets(issue_categories: Optional[List[str]]) -> List[str]:
    if not issue_categories:
        return ["diagnostic"]
    buckets: List[str] = []
    for raw in issue_categories:
        lower = raw.lower()
        if any(k in lower for k in ("display", "screen", "digitizer")):
            buckets.append("display")
        elif any(k in lower for k in ("power", "battery", "charging")):
            buckets.append("battery")
        elif any(k in lower for k in ("mechanical", "peripheral", "hinge", "keyboard", "port")):
            buckets.append("mechanical")
        else:
            buckets.append("diagnostic")
    # Preserve order without duplicates
    deduped = list(dict.fromkeys(buckets))
    if len(deduped) > 1 and "diagnostic" in deduped:
        deduped = [b for b in deduped if b != "diagnostic"]
    return deduped or ["diagnostic"]


def _part_matches_bucket(part_name: str, bucket: str) -> bool:
    if bucket == "diagnostic":
        return False
    lower = part_name.lower()
    return any(kw in lower for kw in _ISSUE_BUCKET_KEYWORDS.get(bucket, ()))


def _aggregate_compatibility(statuses: List[str]) -> str:
    if not statuses:
        return "unknown"
    if all(s == "verified" for s in statuses):
        return "verified"
    if all(s in ("verified", "likely") for s in statuses):
        return "likely"
    if any(s == "unknown" for s in statuses):
        return "unknown"
    return "unknown"


def estimate_repair_cost(
    device_category: Optional[str] = None,
    brand: Optional[str] = None,
    model: Optional[str] = None,
    issue_categories: Optional[List[str]] = None,
    region: str = "US",
    kb_dir: Optional[Union[str, Path]] = None,
) -> Dict[str, Any]:
    """Deterministically estimate repair part + regional labor costs from the knowledge base.

    Never invents part prices when a model or issue part is absent from ``knowledge_base/parts.csv``.

    Args:
        device_category: ``'smartphone'`` or ``'laptop'`` (case-insensitive).
        brand: Optional device brand (used for context in provenance/warnings).
        model: Optional device model name matched against ``knowledge_base/parts.csv``.
        issue_categories: List of diagnosis issue categories (e.g., ``['Display / Digitizer']``).
        region: Regional labor & currency code (``'US'``, ``'EU'``, or ``'IN'``).
        kb_dir: Optional override path to ``knowledge_base/``.

    Returns:
        Structured dictionary containing ``min_cost``, ``max_cost``, ``currency``,
        ``part_cost_range``, ``labor_cost_range``, ``part_availability_status``,
        ``compatibility_status``, ``source``, ``date_checked``, and provenance fields.
    """
    norm_cat = (device_category or "").strip().lower()
    if norm_cat not in ("smartphone", "laptop"):
        return RepairCostEstimate(
            min_cost=None,
            max_cost=None,
            currency="USD",
            region=region.upper(),
            warnings=[
                f"Unsupported or missing device_category '{device_category}'; cannot select repair labor schedule."
            ],
            assumptions=["Supported categories for deterministic cost estimation are 'smartphone' and 'laptop'."],
            evidence_sources=[],
            confidence_or_uncertainty="Unavailable — missing or unsupported device category.",
        ).model_dump()

    labor_rules, bench_date = _load_labor_rules(kb_dir)
    reg_key = region.strip().upper()
    if reg_key not in labor_rules:
        reg_key = "US"
        region_warning: Optional[str] = (
            f"Requested region '{region}' has no labor schedule; defaulted to 'US' (USD)."
        )
    else:
        region_warning = None

    reg_cfg = labor_rules.get(reg_key, {})
    currency = str(reg_cfg.get("currency", "USD"))
    labor_source = str(reg_cfg.get("source", "sample_demo regional labor rule"))
    labor_date = str(reg_cfg.get("date_checked", bench_date or "2026-12-10"))
    cat_rates = reg_cfg.get("rates", {}).get(norm_cat, {})

    buckets = _map_issue_buckets(issue_categories)
    warnings: List[str] = []
    if region_warning:
        warnings.append(region_warning)

    # Sum labor bounds across non-duplicate issue buckets
    labor_min = 0.0
    labor_max = 0.0
    hours_min = 0.0
    hours_max = 0.0
    for bucket in buckets:
        rate = cat_rates.get(bucket) or cat_rates.get("diagnostic") or {"labor_min": 0.0, "labor_max": 0.0, "hours_min": 0.0, "hours_max": 0.0}
        labor_min += float(rate["labor_min"])
        labor_max += float(rate["labor_max"])
        hours_min += float(rate["hours_min"])
        hours_max += float(rate["hours_max"])

    labor_cost_range = {
        "min": round(labor_min, 2),
        "max": round(labor_max, 2),
        "currency": currency,
        "estimated_hours_min": round(hours_min, 2),
        "estimated_hours_max": round(hours_max, 2),
        "issue_buckets": buckets,
        "source": labor_source,
        "date_checked": labor_date,
        "is_estimate": True,
    }

    assumptions: List[str] = [
        f"Regional labor estimate uses '{reg_key}' ({currency}) independent shop benchmark schedule ({hours_min:.2f}-{hours_max:.2f} hrs).",
        "All parts prices and labor bounds come from 'sample_demo' starter data, not live repair shop quotes.",
    ]
    evidence_sources: List[str] = ["knowledge_base/documents/circular_economy_benchmarks.json"]

    # Lookup matching parts in knowledge_base/parts.csv
    all_parts = load_parts(kb_dir)
    model_str = (model or "").strip()
    matched_parts: List[Dict[str, Any]] = []
    excluded_incompatible = 0
    excluded_other_currency = 0

    if model_str:
        model_candidates = [p for p in all_parts if _model_matches(model_str, p["device_model"])]
        for part in model_candidates:
            if part["compatibility_status"] == "incompatible":
                excluded_incompatible += 1
                continue
            if part.get("currency") and part["currency"] != currency:
                excluded_other_currency += 1
                continue
            if buckets == ["diagnostic"] or any(_part_matches_bucket(part["part_name"], b) for b in buckets):
                if part.get("price") is not None:
                    matched_parts.append(part)

        if excluded_incompatible:
            warnings.append(
                f"Excluded {excluded_incompatible} catalog entry marked 'incompatible' for '{model_str}'."
            )
        if not matched_parts and excluded_other_currency:
            warnings.append(
                f"Catalog parts for '{model_str}' exist only in another currency/region; omitted from {currency} total to avoid unverified FX conversion."
            )
    else:
        warnings.append("Device model not provided; part pricing cannot be matched from knowledge_base/parts.csv.")

    if buckets == ["diagnostic"] and model_str:
        assumptions.append(
            "Issue category is general/diagnostic; only bench diagnostic labor is estimated until faulty component is identified."
        )

    if matched_parts and buckets != ["diagnostic"]:
        evidence_sources.append("knowledge_base/parts.csv")
        # Compute part cost envelope across matched buckets
        bucket_mins: List[float] = []
        bucket_maxs: List[float] = []
        used_parts: List[Dict[str, Any]] = []
        for bucket in buckets:
            b_parts = [p for p in matched_parts if _part_matches_bucket(p["part_name"], bucket)]
            if b_parts:
                prices = [float(p["price"]) for p in b_parts if p.get("price") is not None]
                bucket_mins.append(min(prices))
                bucket_maxs.append(max(prices))
                used_parts.extend(b_parts)

        if not used_parts:
            used_parts = matched_parts
            prices = [float(p["price"]) for p in used_parts if p.get("price") is not None]
            part_min, part_max = min(prices), max(prices)
        else:
            part_min, part_max = sum(bucket_mins), sum(bucket_maxs)

        # Deduplicate used_parts by part_id preserving order
        seen_ids = set()
        dedup_parts: List[Dict[str, Any]] = []
        for p in used_parts:
            pid = p.get("part_id")
            if pid not in seen_ids:
                seen_ids.add(pid)
                dedup_parts.append(p)

        agg_compat = _aggregate_compatibility([p["compatibility_status"] for p in dedup_parts])
        avail_status = {
            "verified": "catalog_match_verified",
            "likely": "catalog_match_likely",
            "unknown": "catalog_match_unverified",
        }.get(agg_compat, "unknown")

        total_min = round(part_min + labor_min, 2)
        total_max = round(part_max + labor_max, 2)
        part_dates = sorted({p["date_checked"] for p in dedup_parts if p.get("date_checked")})
        latest_date = part_dates[-1] if part_dates else labor_date

        if agg_compat != "verified":
            warnings.append(
                f"Part compatibility status is '{agg_compat}'; confirm exact sub-model/SKU before ordering."
            )

        return RepairCostEstimate(
            min_cost=total_min,
            max_cost=total_max,
            currency=currency,
            region=reg_key,
            part_cost_range={
                "min": round(part_min, 2),
                "max": round(part_max, 2),
                "currency": currency,
                "part_count": len(dedup_parts),
                "is_estimate": False,
                "source": "knowledge_base/parts.csv (sample_demo)",
                "date_checked": latest_date,
            },
            labor_cost_range=labor_cost_range,
            part_availability_status=avail_status,
            compatibility_status=agg_compat,
            matched_parts=dedup_parts,
            source="knowledge_base/parts.csv + knowledge_base/documents/circular_economy_benchmarks.json",
            date_checked=latest_date,
            confirmed_facts={
                "matched_part_records": dedup_parts,
                "device_brand": brand or None,
                "device_model": model_str,
                "compatibility_status": agg_compat,
            },
            estimates={
                "total_repair_cost_range": {"min": total_min, "max": total_max, "currency": currency},
                "labor_cost_range": labor_cost_range,
            },
            evidence_sources=evidence_sources,
            assumptions=assumptions,
            warnings=warnings,
            confidence_or_uncertainty=(
                f"Moderate (Demo KB) — grounded in {len(dedup_parts)} catalog part(s) "
                f"({agg_compat}) plus {reg_key} labor rate estimate."
            ),
        ).model_dump()

    # Fallback when parts are unavailable or diagnostic-only (no invented part prices)
    if model_str and buckets != ["diagnostic"] and not matched_parts:
        warnings.append(
            f"No compatible parts for '{model_str}' ({', '.join(buckets)}) found in knowledge_base/parts.csv; "
            "total repair cost is omitted rather than fabricated."
        )
    assumptions.append("Part price is omitted because no verified/likely catalog part matched the model and issue.")

    return RepairCostEstimate(
        min_cost=None,
        max_cost=None,
        currency=currency,
        region=reg_key,
        part_cost_range=None,
        labor_cost_range=labor_cost_range,
        part_availability_status="unknown",
        compatibility_status="unknown",
        matched_parts=[],
        source="knowledge_base/documents/circular_economy_benchmarks.json",
        date_checked=labor_date,
        confirmed_facts={
            "matched_part_records": [],
            "device_brand": brand or None,
            "device_model": model_str or None,
            "compatibility_status": "unknown",
        },
        estimates={
            "total_repair_cost_range": None,
            "labor_cost_range": labor_cost_range,
        },
        evidence_sources=evidence_sources,
        assumptions=assumptions,
        warnings=warnings,
        confidence_or_uncertainty=(
            f"Low — {reg_key} labor benchmark estimated ({labor_min:.0f}-{labor_max:.0f} {currency}), "
            "but compatible part pricing is unknown."
        ),
    ).model_dump()
