"""Local 1-page Technician Intake PDF and QR Code generators (fallback when backend is offline)."""

from __future__ import annotations

import io
import json
from typing import Any
from fpdf import FPDF
import qrcode


def _safe_ascii(text: str) -> str:
    """Normalize Unicode punctuation to clean Latin-1/ASCII for built-in PDF Helvetica font."""
    replacements = {
        "—": "-",
        "–": "-",
        "•": "*",
        "₂": "2",
        "→": "->",
        "✓": "[OK]",
        "’": "'",
        "“": '"',
        "”": '"',
    }
    for src, dst in replacements.items():
        text = text.replace(src, dst)
    return text.encode("latin-1", errors="replace").decode("latin-1")


def generate_local_pdf(report: dict[str, Any]) -> bytes:
    """Generate a compact 1-page Technician Intake Summary PDF using fpdf2."""
    pdf = FPDF(format="A4")
    pdf.set_margins(12, 12, 12)
    pdf.set_auto_page_break(auto=False)
    pdf.add_page()
    usable_w = pdf.epw

    # Header band
    pdf.set_fill_color(6, 78, 59)
    pdf.rect(0, 0, 210, 26, style="F")
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Helvetica", "B", 15)
    pdf.set_xy(12, 6)
    pdf.cell(usable_w, 7, "RepairLoop AI - Technician Intake Brief", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 9.5)
    pdf.set_x(12)
    meta_line = f"ID: {report.get('analysis_id', 'N/A')}  |  Generated: {report.get('created_at', '')}  |  Action: {report.get('recommended_action', 'N/A')}"
    pdf.cell(usable_w, 6, _safe_ascii(meta_line), new_x="LMARGIN", new_y="NEXT")

    pdf.set_text_color(15, 23, 42)
    pdf.set_xy(12, 31)

    # Device Info
    pdf.set_font("Helvetica", "B", 11)
    pdf.cell(usable_w, 6, "1. Device & Reported Symptoms", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 9.5)
    pdf.set_x(12)
    pdf.multi_cell(
        usable_w,
        5,
        _safe_ascii(
            f"Category: {report.get('category', 'N/A')}   |   Model: {report.get('brand_model', 'N/A')}\n"
            f"Symptoms: {report.get('symptoms', 'N/A')}"
        ),
        new_x="LMARGIN",
        new_y="NEXT",
    )
    pdf.ln(2)

    # Hazard Alerts
    hazards = report.get("hazard_alerts", [])
    if hazards:
        pdf.set_x(12)
        pdf.set_fill_color(254, 242, 242)
        pdf.set_draw_color(220, 38, 38)
        pdf.set_font("Helvetica", "B", 10)
        pdf.set_text_color(185, 28, 28)
        h_text = " | ".join(f"{h.get('title', '')}: {h.get('prohibition', '')}" for h in hazards)
        pdf.multi_cell(usable_w, 5, _safe_ascii(f"SAFETY ALERT: {h_text}"), border=1, fill=True, new_x="LMARGIN", new_y="NEXT")
        pdf.set_text_color(15, 23, 42)
        pdf.ln(2)

    # Visible vs Unconfirmed
    pdf.set_x(12)
    pdf.set_font("Helvetica", "B", 11)
    pdf.cell(usable_w, 6, "2. Visible Observations vs. Unconfirmed Internal Faults", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "B", 9.5)
    pdf.set_x(12)
    pdf.cell(usable_w, 5, "Visible Observations (From Uploaded Photo):", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 9)
    for item in report.get("visible_observations", [])[:4]:
        pdf.set_x(12)
        pdf.multi_cell(usable_w, 4.5, _safe_ascii(f"  * {item}"), new_x="LMARGIN", new_y="NEXT")

    pdf.set_x(12)
    pdf.set_font("Helvetica", "B", 9.5)
    pdf.cell(usable_w, 5, "Unconfirmed Internal Fault Hypotheses (Requires Bench Check):", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 9)
    for fault in report.get("unconfirmed_faults", [])[:3]:
        pdf.set_x(12)
        pdf.multi_cell(
            usable_w,
            4.5,
            _safe_ascii(f"  * {fault.get('category')} [{fault.get('confidence')}]: {fault.get('uncertainty_note')}"),
            new_x="LMARGIN",
            new_y="NEXT",
        )
    pdf.ln(2)

    # Recommended Checks & Repair Estimate
    repair_opt = report.get("repair_option", {})
    pdf.set_x(12)
    pdf.set_font("Helvetica", "B", 11)
    pdf.cell(usable_w, 6, "3. Recommended Bench Checks & Repair Estimate", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 9)
    for chk in report.get("recommended_checks", [])[:3]:
        pdf.set_x(12)
        pdf.multi_cell(usable_w, 4.5, _safe_ascii(f"  - {chk}"), new_x="LMARGIN", new_y="NEXT")
    pdf.set_x(12)
    pdf.multi_cell(
        usable_w,
        4.8,
        _safe_ascii(
            f"Repair Option: {repair_opt.get('title', 'N/A')} | Skill: {repair_opt.get('skill_level', 'N/A')}\n"
            f"Cost Estimate: {repair_opt.get('cost_label', 'N/A')} (Source: {repair_opt.get('cost_source', 'N/A')}, Checked: {repair_opt.get('date_checked', 'N/A')})"
        ),
        new_x="LMARGIN",
        new_y="NEXT",
    )
    pdf.ln(2)

    # Circular Comparison Summary
    pdf.set_x(12)
    pdf.set_font("Helvetica", "B", 11)
    pdf.cell(usable_w, 6, "4. Repair vs. Reuse vs. Recycle Summary", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 9)
    for row in report.get("comparison", []):
        pdf.set_x(12)
        pdf.cell(
            usable_w,
            4.6,
            _safe_ascii(
                f"  * {row.get('pathway')}: Cost {row.get('cost_range_label')} | CO2e Saved: {row.get('co2_saved_kg')} kg | E-Waste Diverted: {row.get('ewaste_diverted_g')} g"
            ),
            new_x="LMARGIN",
            new_y="NEXT",
        )

    # Footer Disclaimer
    pdf.set_xy(12, 270)
    pdf.set_draw_color(203, 213, 225)
    pdf.line(12, 268, 198, 268)
    pdf.set_font("Helvetica", "I", 8)
    pdf.set_text_color(71, 85, 105)
    pdf.multi_cell(
        usable_w,
        4,
        _safe_ascii(
            "Disclaimer: RepairLoop AI is a decision-support tool, not a certified diagnosis. Photos cannot confirm hidden internal or electrical faults. "
            "Never puncture or open swollen lithium-ion batteries; refer hazardous work to qualified technicians."
        ),
        new_x="LMARGIN",
        new_y="NEXT",
    )

    output = pdf.output()
    return bytes(output) if isinstance(output, (bytes, bytearray)) else output.encode("latin-1")


def generate_local_qr(report: dict[str, Any]) -> bytes:
    """Generate a scannable QR code PNG encoding the technician handoff payload."""
    payload = {
        "id": report.get("analysis_id"),
        "cat": report.get("category"),
        "model": report.get("brand_model"),
        "action": report.get("recommended_action"),
        "skill": report.get("repair_option", {}).get("skill_level"),
        "hazards": [h.get("title") for h in report.get("hazard_alerts", [])],
        "cost": report.get("repair_option", {}).get("cost_label"),
    }
    qr = qrcode.QRCode(version=None, error_correction=qrcode.constants.ERROR_CORRECT_M, box_size=8, border=2)
    qr.add_data(json.dumps(payload, separators=(",", ":")))
    qr.make(fit=True)
    img = qr.make_image(fill_color="#064E3B", back_color="white")
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()
