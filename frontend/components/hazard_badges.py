"""Glowing DIY skill badges, compatibility pills, safety alerts, and responsible AI disclaimers."""

from __future__ import annotations

from html import escape
from typing import Any
import streamlit as st

from assets.animations import render_html
from assets.icons import get_icon

_SKILL_CLASS_MAP = {
    "Beginner Friendly": ("beginner", "🟢"),
    "Intermediate DIY": ("intermediate", "🔵"),
    "Intermediate Skill Required": ("intermediate", "🔵"),
    "Advanced Micro-Soldering": ("advanced", "🟡"),
    "Certified Technician Only": ("pro-only", "🔴"),
    "Professional Repair Recommended": ("pro-only", "🔴"),
}

_COMPAT_CLASS_MAP = {
    "verified": ("rl-compat-verified", "✓ Verified Match"),
    "likely": ("rl-compat-likely", "~ Likely Compatible"),
    "unknown": ("rl-compat-unknown", "? Unknown / Verify SKU"),
    "incompatible": ("rl-compat-incompatible", "✕ Incompatible"),
}


def skill_badge_html(skill_level: str, estimated_time: str = "") -> str:
    """Return HTML markup for a glowing DIY skill-level badge."""
    cls, dot = _SKILL_CLASS_MAP.get(skill_level, ("intermediate", "🔵"))
    time_part = f" • {escape(estimated_time)}" if estimated_time else ""
    return f'<span class="rl-badge {cls}">{dot} {escape(skill_level)}{time_part}</span>'


def compatibility_badge_html(status: str) -> str:
    """Return HTML markup for explicit part compatibility/availability status."""
    norm = (status or "unknown").strip().lower()
    cls, label = _COMPAT_CLASS_MAP.get(norm, ("rl-compat-unknown", f"? {norm.title()}"))
    return f'<span class="rl-badge {cls}">{escape(label)}</span>'


def render_skill_badge(skill_level: str, estimated_time: str = "") -> None:
    """Render a DIY skill-level badge inside Streamlit."""
    st.markdown(skill_badge_html(skill_level, estimated_time), unsafe_allow_html=True)


def render_hazard_alerts(hazards: list[dict[str, Any]]) -> None:
    """Render permanently readable, high-visibility safety alerts with explicit prohibitions."""
    if not hazards:
        return

    for hazard in hazards:
        severity = (hazard.get("severity") or "caution").lower()
        box_cls = "critical" if severity == "critical" else "caution"
        title = hazard.get("title", "Safety Caution")
        summary = hazard.get("summary", "")
        prohibition = hazard.get("prohibition", "")
        action = hazard.get("action", "")
        tag = "CRITICAL SAFETY ALERT" if severity == "critical" else "SAFETY CAUTION"
        accent = "#FCA5A5" if severity == "critical" else "#FCD34D"

        render_html(
            f"""
            <div class="rl-hazard-box {box_cls}" role="alert">
                <div style="display:flex;align-items:center;justify-content:space-between;gap:0.6rem;flex-wrap:wrap;margin-bottom:0.45rem;">
                    <div style="display:flex;align-items:center;gap:0.45rem;font-weight:800;font-size:1rem;color:{accent};">
                        {get_icon("shield_alert")}
                        <span>{escape(title)}</span>
                    </div>
                    <span class="rl-badge {'pro-only' if severity == 'critical' else 'advanced'}">{tag}</span>
                </div>
                <p style="margin:0 0 0.45rem 0;font-size:0.91rem;color:#F8FAFC;">{escape(summary)}</p>
                <p style="margin:0 0 0.38rem 0;font-size:0.89rem;font-weight:700;color:{accent};">
                    DO NOT: {escape(prohibition)}
                </p>
                <p style="margin:0;font-size:0.87rem;color:#E2E8F0;">
                    <strong>Recommended Safety Action:</strong> {escape(action)}
                </p>
            </div>
            """
        )


def render_responsible_ai_disclaimer() -> None:
    """Render mandatory decision-support & photo-limitation responsible AI banner."""
    render_html(
        """
        <div class="rl-disclaimer-box" role="note">
            <div style="font-weight:800;font-size:0.94rem;color:#00E5FF;margin-bottom:0.32rem;">
                Responsible AI & Safety Guardrail Notice
            </div>
            <div style="font-size:0.86rem;line-height:1.58;color:#CBD5E1;">
                <strong>Decision-Support Only:</strong> RepairLoop AI provides structured triage guidance, not a certified
                hardware diagnosis. <strong>Visual Limitations:</strong> Uploaded photos cannot confirm hidden internal,
                thermal, or electrical faults (such as shorted motherboard rails or degraded battery management circuits).
                <strong>Battery & High-Risk Rule:</strong> Never open, pry, heat, crush, or puncture a swollen lithium-ion
                battery — always refer risky repairs to a qualified technician or certified e-waste facility.
            </div>
        </div>
        """
    )
