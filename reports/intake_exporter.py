"""1-Page Technician Intake Sheet PDF & QR Exporter (ReportLab + qrcode)."""

from __future__ import annotations

import io
import json
from pathlib import Path
from typing import Any, Dict, List

import qrcode
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas

_LOGO_PATH = Path(__file__).resolve().parent.parent / "frontend" / "public" / "logo.jpg"


def _wrap_text(text: str, max_chars: int = 88) -> List[str]:
    words = str(text or "").split()
    if not words:
        return []
    lines: List[str] = []
    current = words[0]
    for word in words[1:]:
        if len(current) + 1 + len(word) <= max_chars:
            current += " " + word
        else:
            lines.append(current)
            current = word
    lines.append(current)
    return lines


def _extract_summary(report: Dict[str, Any]) -> Dict[str, Any]:
    """Normalize both backend AnalysisSession/orchestrator and frontend report schemas."""
    analysis_id = str(report.get("analysis_id", "N/A"))
    created_at = str(report.get("created_at") or report.get("timestamp") or "")[:19]
    user_input = report.get("user_input") or {}

    category = str(
        report.get("device_category")
        or report.get("category")
        or user_input.get("device_category")
        or "Device"
    )
    brand = str(report.get("brand") or user_input.get("brand") or "").strip()
    model = str(report.get("model") or user_input.get("model") or "").strip()
    brand_model = str(report.get("brand_model") or f"{brand} {model}".strip() or "Unspecified Model")
    symptoms = str(
        report.get("symptoms")
        or user_input.get("symptom_description")
        or user_input.get("symptom_text")
        or report.get("confirmed_facts", {}).get("symptom_description")
        or "N/A"
    )

    agents = report.get("agent_outputs") or report.get("agents") or {}
    diag = (agents.get("diagnosis") or {}).get("findings", {}) if isinstance(agents.get("diagnosis"), dict) else {}
    rep = (agents.get("repairability") or {}).get("findings", {}) if isinstance(agents.get("repairability"), dict) else {}
    sust = (agents.get("sustainability") or {}).get("findings", {}) if isinstance(agents.get("sustainability"), dict) else {}
    dec = (agents.get("decision") or {}).get("findings", {}) if isinstance(agents.get("decision"), dict) else {}

    recommendation = str(
        report.get("recommended_action")
        or dec.get("recommended_action")
        or report.get("final_recommendation")
        or "PENDING"
    )

    visible = list(report.get("visible_observations") or diag.get("visible_damage") or [])
    unconfirmed = list(
        report.get("unconfirmed_faults")
        or diag.get("unconfirmed_internal_faults")
        or diag.get("possible_faults")
        or []
    )
    checks = list(report.get("recommended_checks") or diag.get("required_checks") or [])

    warnings: List[str] = []
    for h in report.get("hazard_alerts", []):
        if isinstance(h, dict):
            warnings.append(f"{h.get('title', 'Safety')}: {h.get('prohibition', h.get('guidance', ''))}")
        else:
            warnings.append(str(h))
    warnings.extend(str(w) for w in (report.get("warnings") or report.get("safety_warnings") or []))
    if isinstance(agents.get("diagnosis"), dict):
        warnings.extend(str(w) for w in agents["diagnosis"].get("warnings", []))
    warnings = list(dict.fromkeys(w for w in warnings if w))

    # Cost & Carbon summary
    repair_opt = report.get("repair_option") or {}
    cost_range = rep.get("estimated_cost_range") or {}
    if repair_opt.get("cost_label"):
        cost_label = str(repair_opt["cost_label"])
    elif isinstance(cost_range, dict) and cost_range.get("min_usd") is not None:
        cost_label = f"${cost_range.get('min_usd')} - ${cost_range.get('max_usd')} USD (estimate)"
    elif isinstance(cost_range, dict) and cost_range.get("min") is not None:
        cost_label = f"${cost_range.get('min')} - ${cost_range.get('max')} {cost_range.get('currency', 'USD')} (estimate)"
    else:
        cost_label = "Pending verified quote"

    comp = report.get("comparison") or []
    repair_row = next((c for c in comp if isinstance(c, dict) and c.get("pathway") == "Repair"), {})
    co2_val = repair_row.get("co2_saved_kg")
    if co2_val is None:
        co2_obj = sust.get("repair_co2e_saved_kg") or sust.get("co2e_avoided_kg")
        if isinstance(co2_obj, dict):
            co2_val = co2_obj.get("value")
        elif isinstance(co2_obj, (int, float)):
            co2_val = co2_obj
    co2_label = f"~{co2_val} kg CO2e avoided (modeled estimate)" if co2_val is not None else "Estimate unavailable"

    memory_ctx = report.get("memory_context") or (report.get("model_estimates") or {}).get("memory_context") or {}
    memory_summary = str(memory_ctx.get("summary") or "Baseline triage (no prior memory)")

    return {
        "analysis_id": analysis_id,
        "created_at": created_at,
        "category": category,
        "brand_model": brand_model,
        "symptoms": symptoms,
        "recommendation": recommendation,
        "visible": visible,
        "unconfirmed": unconfirmed,
        "checks": checks,
        "warnings": warnings,
        "cost_label": cost_label,
        "co2_label": co2_label,
        "diy_skill": str(repair_opt.get("skill_level") or rep.get("diy_skill_level") or "Technician / Intermediate"),
        "memory_summary": memory_summary,
    }


def generate_intake_qr(report: Dict[str, Any]) -> bytes:
    """Generate a scannable PNG QR code summarizing the Technician Intake Sheet."""
    summary = _extract_summary(report)
    qr_payload = {
        "analysis_id": summary["analysis_id"],
        "device": summary["brand_model"],
        "verdict": summary["recommendation"],
        "cost_est": summary["cost_label"],
        "co2_est": summary["co2_label"],
        "hazards": len(summary["warnings"]),
    }
    qr = qrcode.QRCode(version=None, error_correction=qrcode.constants.ERROR_CORRECT_M, box_size=8, border=2)
    qr.add_data(json.dumps(qr_payload, ensure_ascii=True))
    qr.make(fit=True)
    img = qr.make_image(fill_color="#0B0F17", back_color="white")

    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def generate_intake_pdf(report: Dict[str, Any]) -> bytes:
    """Generate a single-page A4 Technician Intake Sheet PDF with embedded QR code."""
    summary = _extract_summary(report)
    qr_bytes = generate_intake_qr(report)

    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    width, height = A4  # 595 x 842 pt
    margin = 36

    # Top header banner (#0B0F17 obsidian-slate)
    c.setFillColor(colors.HexColor("#0B0F17"))
    c.rect(0, height - 82, width, 82, stroke=0, fill=1)

    text_x = margin
    if _LOGO_PATH.exists():
        c.drawImage(ImageReader(str(_LOGO_PATH)), margin, height - 66, width=48, height=48, mask="auto")
        text_x = margin + 58

    c.setFillColor(colors.HexColor("#34D399"))
    c.setFont("Helvetica-Bold", 9)
    c.drawString(text_x, height - 24, "REPAIRLOOP AI  |  CIRCULAR ELECTRONICS DECISION-SUPPORT")

    c.setFillColor(colors.white)
    c.setFont("Helvetica-Bold", 16)
    c.drawString(text_x, height - 46, "1-Page Technician Intake Sheet")

    c.setFillColor(colors.HexColor("#CBD5E1"))
    c.setFont("Helvetica", 8.5)
    c.drawString(
        text_x,
        height - 64,
        f"ID: {summary['analysis_id']}   |   Date: {summary['created_at'] or 'N/A'}   |   Verdict: {summary['recommendation']}",
    )

    y = height - 106

    def draw_section_title(title: str) -> None:
        nonlocal y
        c.setFillColor(colors.HexColor("#0F172A"))
        c.setFont("Helvetica-Bold", 11)
        c.drawString(margin, y, title)
        c.setStrokeColor(colors.HexColor("#CBD5E1"))
        c.line(margin, y - 4, width - margin, y - 4)
        y -= 18

    # 1. Device & Symptoms
    draw_section_title("1. Device Intake & Reported Symptoms")
    c.setFont("Helvetica", 9.5)
    c.setFillColor(colors.HexColor("#1E293B"))
    c.drawString(margin, y, f"Category: {summary['category']}    |    Model: {summary['brand_model']}    |    DIY Level: {summary['diy_skill']}")
    y -= 14
    for line in _wrap_text(f"Symptoms: {summary['symptoms']}", 92)[:3]:
        c.drawString(margin, y, line)
        y -= 12
    c.setFillColor(colors.HexColor("#475569"))
    c.setFont("Helvetica-Oblique", 8.5)
    for line in _wrap_text(f"Hindsight Memory Context: {summary['memory_summary']}", 96)[:2]:
        c.drawString(margin, y, line)
        y -= 11
    y -= 8

    # 2. Safety & Hazard Alerts
    if summary["warnings"]:
        wrapped_warnings = [line for w in summary["warnings"][:4] for line in _wrap_text(f"- {w}", 88)]
        box_h = 24 + 11 * len(wrapped_warnings)
        c.setFillColor(colors.HexColor("#FEF2F2"))
        c.setStrokeColor(colors.HexColor("#DC2626"))
        c.rect(margin, y - box_h + 10, width - 2 * margin, box_h, stroke=1, fill=1)
        c.setFillColor(colors.HexColor("#B91C1C"))
        c.setFont("Helvetica-Bold", 9.5)
        c.drawString(margin + 8, y - 4, "SAFETY & HAZARD WARNINGS")
        c.setFont("Helvetica", 8.5)
        wy = y - 18
        for line in wrapped_warnings:
            c.drawString(margin + 8, wy, line)
            wy -= 11
        y -= box_h + 10

    # 3. Visible Observations vs Unconfirmed Faults
    draw_section_title("2. Visible Observations vs. Unconfirmed Internal Faults")
    c.setFont("Helvetica-Bold", 9.5)
    c.setFillColor(colors.HexColor("#065F46"))
    c.drawString(margin, y, "Directly Observed / Visible Signs:")
    y -= 13
    c.setFont("Helvetica", 9)
    c.setFillColor(colors.HexColor("#1E293B"))
    for obs in (summary["visible"] or ["No visual observations supplied; text-only triage."])[:4]:
        for line in _wrap_text(f"* {obs}", 90)[:2]:
            c.drawString(margin + 8, y, line)
            y -= 12

    y -= 4
    c.setFont("Helvetica-Bold", 9.5)
    c.setFillColor(colors.HexColor("#9A3412"))
    c.drawString(margin, y, "Unconfirmed Internal Possibilities (Require Physical Check):")
    y -= 13
    c.setFont("Helvetica", 9)
    c.setFillColor(colors.HexColor("#1E293B"))
    for item in (summary["unconfirmed"] or ["Internal board/connector state cannot be confirmed without opening."])[:3]:
        txt = f"{item.get('category', '')}: {item.get('uncertainty_note', '')}" if isinstance(item, dict) else str(item)
        for line in _wrap_text(f"* {txt}", 90)[:2]:
            c.drawString(margin + 8, y, line)
            y -= 12
    y -= 8

    # 4. Recommended Bench Checks
    draw_section_title("3. Recommended Technician Bench Checks")
    c.setFont("Helvetica", 9)
    c.setFillColor(colors.HexColor("#1E293B"))
    for chk in (summary["checks"] or ["Perform power-rail, display, and port diagnostics before quoting parts."])[:4]:
        for line in _wrap_text(f"[ ] {chk}", 90)[:2]:
            c.drawString(margin + 8, y, line)
            y -= 12
    y -= 10

    # 5. Cost & Carbon Summary + Embedded QR Code
    draw_section_title("4. Cost & Circular Sustainability Summary (Labeled Estimates)")
    qr_size = 96
    qr_x = width - margin - qr_size
    qr_y = max(56, y - qr_size + 10)

    c.setFont("Helvetica-Bold", 9.5)
    c.setFillColor(colors.HexColor("#0F172A"))
    c.drawString(margin, y, f"Estimated Repair Cost: {summary['cost_label']}")
    y -= 15
    c.drawString(margin, y, f"Environmental Estimate: {summary['co2_label']}")
    y -= 15
    c.setFont("Helvetica", 8.5)
    c.setFillColor(colors.HexColor("#475569"))
    for line in _wrap_text(f"Recommended Next Action: {summary['recommendation']}", 62):
        c.drawString(margin, y, line)
        y -= 11

    c.drawImage(ImageReader(io.BytesIO(qr_bytes)), qr_x, qr_y, width=qr_size, height=qr_size)
    c.setFont("Helvetica", 7.5)
    c.setFillColor(colors.HexColor("#475569"))
    c.drawCentredString(qr_x + qr_size / 2, qr_y - 10, "Scan for Intake JSON")

    # Footer disclaimer
    c.setStrokeColor(colors.HexColor("#CBD5E1"))
    c.line(margin, 40, width - margin, 40)
    c.setFont("Helvetica", 7.5)
    c.setFillColor(colors.HexColor("#64748B"))
    c.drawString(
        margin,
        28,
        "Scope Note: RepairLoop AI is a decision-support tool, not a certified diagnosis. Costs & CO2e impacts are labeled estimates.",
    )

    c.showPage()
    c.save()
    return buf.getvalue()
