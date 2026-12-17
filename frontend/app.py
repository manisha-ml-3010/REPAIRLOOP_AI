"""RepairLoop AI — Futuristic 3D Animated Streamlit Entrypoint."""

from __future__ import annotations

from html import escape
import os
from typing import Any
import streamlit as st

from assets.animations import (
    PIPELINE_STAGES,
    animate_pipeline_execution,
    inject_global_styles,
    render_hero_banner,
    render_html,
    render_navbar,
    render_pipeline_stepper,
)
from assets.icons import get_icon
from assets.hero_frames import render_cinematic_hero
from assets.three_scene import mount_3d_ai_core
from components.cost_carbon_chart import render_cost_carbon_chart
from components.hazard_badges import (
    compatibility_badge_html,
    render_hazard_alerts,
    render_responsible_ai_disclaimer,
    skill_badge_html,
)
from components.intake_form import render_intake_form
from components.uncertainty_dialog import open_uncertainty_dialog
from utils.api_client import RepairLoopAPIClient
from utils.mock_data import SEEDED_HISTORY


st.set_page_config(
    page_title="RepairLoop AI | Intelligent Device Repair",
    page_icon="♻️",
    layout="wide",
    initial_sidebar_state="collapsed",
)


def _init_session_state() -> None:
    """Initialize persistent session keys across page transitions."""
    if "api_base_url" not in st.session_state:
        st.session_state["api_base_url"] = os.getenv("REPAIRLOOP_API_URL", "http://localhost:8000")
    if "analysis_history" not in st.session_state:
        st.session_state["analysis_history"] = list(SEEDED_HISTORY)
    if "full_reports_by_id" not in st.session_state:
        st.session_state["full_reports_by_id"] = {}
    if "current_report" not in st.session_state:
        st.session_state["current_report"] = None
    if "last_intake" not in st.session_state:
        st.session_state["last_intake"] = None
    if "clarification_answers" not in st.session_state:
        st.session_state["clarification_answers"] = {}
    if "show_uncertainty_dialog" not in st.session_state:
        st.session_state["show_uncertainty_dialog"] = False
    if "rerun_with_clarification" not in st.session_state:
        st.session_state["rerun_with_clarification"] = False


def _save_to_history(report: dict[str, Any]) -> None:
    """Record or update an assessment summary in session history."""
    aid = report.get("analysis_id")
    if not aid:
        return
    st.session_state["full_reports_by_id"][aid] = report

    repair_opt = report.get("repair_option", {})
    comp = report.get("comparison", [])
    repair_row = next((c for c in comp if c.get("pathway") == "Repair"), {})
    summary_entry = {
        "analysis_id": aid,
        "created_at": report.get("created_at", ""),
        "category": report.get("category", "Smartphones"),
        "brand_model": report.get("brand_model", "Unspecified"),
        "symptoms": report.get("symptoms", ""),
        "recommended_action": report.get("recommended_action", "Repair"),
        "skill_level": repair_opt.get("skill_level", "Intermediate DIY"),
        "hazard_alerts": report.get("hazard_alerts", []),
        "estimated_cost_range": repair_opt.get("cost_label", "N/A"),
        "co2_saved_kg": float(repair_row.get("co2_saved_kg", 0.0)),
        "confidence": "Clarified" if report.get("clarifications_applied") else "Initial Triage",
    }
    existing = [item for item in st.session_state["analysis_history"] if item.get("analysis_id") != aid]
    st.session_state["analysis_history"] = [summary_entry] + existing


def _run_orchestrated_analysis(
    client: RepairLoopAPIClient,
    intake: dict[str, Any],
    clarifications: dict[str, str] | None = None,
) -> dict[str, Any]:
    """Submit to POST /api/v1/analyze, animate multi-agent pipeline, and poll GET /api/v1/analysis/{id}."""
    initial_payload, used_mock = client.submit_analysis(
        category=intake["category"],
        brand_model=intake["brand_model"],
        symptoms=intake["symptoms"],
        image_bytes=intake.get("image_bytes"),
        image_name=intake.get("image_name"),
        image_meta=intake.get("image_meta"),
        clarifications=clarifications,
        user_id=intake.get("user_id", "guest"),
    )

    analysis_id = initial_payload.get("analysis_id", "")

    def _poll_step(stage_idx: int) -> tuple[int, str, Any]:
        if used_mock:
            return stage_idx, "", initial_payload
        polled, _ = client.get_analysis(analysis_id, fallback_report=initial_payload)
        merged = {**initial_payload, **{k: v for k, v in polled.items() if v}}
        status_str = str(polled.get("status", "")).lower()
        msg = polled.get("stage_message", "")
        if status_str in ("completed", "complete", "partial"):
            return len(PIPELINE_STAGES) - 1, msg, merged
        return stage_idx, msg, merged

    final_report = animate_pipeline_execution(poll_fn=_poll_step, step_delay_s=0.1)
    if not final_report or not final_report.get("comparison"):
        final_report = initial_payload
    return final_report


def _render_sidebar(backend_online: bool) -> RepairLoopAPIClient:
    """Keep backend controls in the main page without displaying the sidebar."""

    st.markdown(
        """
        <style>
        [data-testid="stSidebar"],
        [data-testid="stSidebarNav"],
        [data-testid="collapsedControl"],
        [data-testid="stSidebarCollapsedControl"] {
            display: none !important;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )

    history = st.session_state.get("analysis_history", [])
    total_co2 = sum(
        float(h.get("co2_saved_kg", 0.0))
        for h in history
    )

    with st.expander("FastAPI Backend & Assessment Metrics", expanded=False):
        api_url = st.text_input(
            "FastAPI Backend URL",
            value=st.session_state["api_base_url"],
        )

        st.session_state["api_base_url"] = (
            api_url.strip() or "http://localhost:8000"
        )

        if backend_online:
            st.success("Live FastAPI backend reachable")
        else:
            st.info("FastAPI offline — standalone demo fallback active.")

        col1, col2 = st.columns(2)

        with col1:
            st.metric("Saved Assessments", len(history))

        with col2:
            st.metric("Cumulative CO₂e Potential", f"{total_co2:.0f} kg")

        st.caption(
            "Responsible AI: Outputs support repair/circular decisions only "
            "and never replace certified bench testing."
        )

    return RepairLoopAPIClient(
        base_url=st.session_state["api_base_url"]
    )


def _derive_dashboard_metrics(report: dict[str, Any]) -> dict[str, Any]:
    """Derive 5 diagnostic dashboard KPI values directly from the report payload."""
    hazards = report.get("hazard_alerts", [])
    has_critical = any((h.get("severity") or "").lower() == "critical" for h in hazards)
    severity_label = "Critical Hazard" if has_critical else ("Caution Required" if hazards else "Standard Triage")
    severity_pct = 92 if has_critical else (62 if hazards else 28)

    faults = report.get("unconfirmed_faults", [])
    primary_fault = faults[0].get("category", "Pending Bench Inspection") if faults else "General Triage"
    conf_text = faults[0].get("confidence", "Moderate") if faults else "Initial"
    conf_low = conf_text.lower()
    if "high" in conf_low:
        conf_pct = 86
    elif "medium" in conf_low:
        conf_pct = 62
    else:
        conf_pct = 40

    if report.get("needs_clarification"):
        conf_pct = max(28, conf_pct - 18)

    repair_opt = report.get("repair_option", {})
    return {
        "primary_fault": primary_fault,
        "severity_label": severity_label,
        "severity_pct": severity_pct,
        "recommendation": report.get("recommended_action", "Repair"),
        "cost_label": repair_opt.get("cost_label", "Estimate Pending"),
        "confidence_label": conf_text,
        "confidence_pct": conf_pct,
        "condition_model": report.get("brand_model", "Unspecified"),
        "condition_category": report.get("category", "Device"),
    }


def _render_structured_report(report: dict[str, Any], client: RepairLoopAPIClient) -> None:
    """Render futuristic AI diagnostic dashboard, safety alerts, comparison panels, and PDF/QR exports."""
    st.markdown('<div id="rl-sec-dashboard" class="rl-section-anchor"></div>', unsafe_allow_html=True)

    st.markdown(
        render_pipeline_stepper(len(PIPELINE_STAGES), "Structured Circular Assessment Ready"),
        unsafe_allow_html=True,
    )

    repair_opt = report.get("repair_option", {})
    skill_level = repair_opt.get("skill_level", "Intermediate DIY")
    est_time = repair_opt.get("estimated_time", "")
    kpi = _derive_dashboard_metrics(report)

    # Futuristic 5-Card AI Diagnostic KPI Overview
    render_html(
        f"""
        <div class="rl-kpi-grid" data-rl-reveal="1">
            <div class="rl-kpi-card">
                <div class="rl-kpi-label">AI Diagnosis</div>
                <div class="rl-kpi-value">{escape(kpi['primary_fault'])}</div>
                <div class="rl-kpi-sub">Primary fault hypothesis (requires bench check)</div>
                <div class="rl-glow-bar-track"><div class="rl-glow-bar-fill" style="width:78%;"></div></div>
            </div>
            <div class="rl-kpi-card">
                <div class="rl-kpi-label">Damage Severity</div>
                <div class="rl-kpi-value">{escape(kpi['severity_label'])}</div>
                <div class="rl-kpi-sub">{len(report.get('hazard_alerts', []))} active safety alert(s)</div>
                <div class="rl-glow-bar-track"><div class="rl-glow-bar-fill" style="width:{kpi['severity_pct']}%;"></div></div>
            </div>
            <div class="rl-kpi-card">
                <div class="rl-kpi-label">Repair Recommendation</div>
                <div class="rl-kpi-value">{escape(kpi['recommendation'])}</div>
                <div class="rl-kpi-sub">{escape(kpi['cost_label'])}</div>
                <div class="rl-glow-bar-track"><div class="rl-glow-bar-fill" style="width:84%;"></div></div>
            </div>
            <div class="rl-kpi-card">
                <div class="rl-kpi-label">Diagnostic Confidence</div>
                <div class="rl-kpi-value">{escape(kpi['confidence_label'])}</div>
                <div class="rl-kpi-sub">{'Clarification requested' if report.get('needs_clarification') else 'Context aligned'}</div>
                <div class="rl-glow-bar-track"><div class="rl-glow-bar-fill" style="width:{kpi['confidence_pct']}%;"></div></div>
            </div>
            <div class="rl-kpi-card">
                <div class="rl-kpi-label">Device Condition</div>
                <div class="rl-kpi-value">{escape(kpi['condition_model'])}</div>
                <div class="rl-kpi-sub">{escape(kpi['condition_category'])} • {len(report.get('recommended_checks', []))} bench checks</div>
                <div class="rl-glow-bar-track"><div class="rl-glow-bar-fill" style="width:70%;"></div></div>
            </div>
        </div>
        """
    )

    # 1. Summary Header + Clarification Trigger
    hdr_col1, hdr_col2 = st.columns([3.2, 1.1])
    with hdr_col1:
        render_html(
            f"""
            <div class="rl-card rl-stagger" data-rl-reveal="1" style="--stagger-index: 0;">
                <div class="rl-card-title">
                    <span>AI Diagnostic Dossier • <span class="rl-mono">{escape(report.get('analysis_id', 'N/A'))}</span></span>
                    <span class="rl-badge beginner">{escape(report.get('recommended_action', 'Repair'))}</span>
                </div>
                <div style="display:flex;flex-wrap:wrap;gap:0.75rem;margin-bottom:0.55rem;font-size:0.9rem;color:#E2E8F0;">
                    <span><strong>Category:</strong> {escape(report.get('category', 'N/A'))}</span>
                    <span>•</span>
                    <span><strong>Brand / Model:</strong> {escape(report.get('brand_model', 'N/A'))}</span>
                    <span>•</span>
                    <span><strong>Timestamp:</strong> {escape(report.get('created_at', 'N/A'))}</span>
                </div>
                <div class="rl-muted" style="margin-bottom:0.6rem;">
                    <strong>User-Reported Symptoms:</strong> {escape(report.get('symptoms', 'N/A'))}
                </div>
                <div>{skill_badge_html(skill_level, est_time)}</div>
            </div>
            """
        )
    with hdr_col2:
        st.markdown('<div style="height:0.35rem;"></div>', unsafe_allow_html=True)
        if st.button("Clarify Info / Safety Check", width="stretch", key="btn_open_clarify"):
            st.session_state["show_uncertainty_dialog"] = True
            st.rerun()
        if report.get("needs_clarification"):
            st.warning("Missing or conflicting info detected — click above to clarify.")

    # 2. Hindsight Memory Learning Indicator + Safety Alerts + Responsible AI Disclaimer
    mem_ctx = report.get("memory_context") or {}
    mem_stage = str(mem_ctx.get("personalization_stage") or "Baseline (Interaction 1 — Generic Assessment)")
    mem_mode = str(mem_ctx.get("mode") or "local_fallback")
    mem_summary = str(mem_ctx.get("summary") or "No prior session history; baseline triage applied.")
    mem_count = int(mem_ctx.get("interaction_count") or 0)
    mem_badge_cls = "beginner" if mem_count > 0 else "intermediate"
    render_html(
        f"""
        <div class="rl-card rl-stagger" data-rl-reveal="1" style="--stagger-index: 1; border-color: rgba(20, 241, 217, 0.35);">
            <div class="rl-card-title">
                <span>Vectorize Hindsight Memory Learning Layer</span>
                <span class="rl-badge {mem_badge_cls}">{escape(mem_stage)}</span>
            </div>
            <div class="rl-muted" style="font-size:0.86rem;">
                <strong>Recalled Context:</strong> {escape(mem_summary)}
                <span class="rl-subtle" style="margin-left:0.5rem;">(Engine: {escape(mem_mode)})</span>
            </div>
        </div>
        """
    )
    render_hazard_alerts(report.get("hazard_alerts", []))
    render_responsible_ai_disclaimer()

    # 3. Confirmed Visible Observations vs. Unconfirmed Internal Faults
    obs_col, fault_col = st.columns(2, gap="large")
    with obs_col:
        obs_items = "".join(
            f"<li style='margin-bottom:0.38rem;'>{escape(item)}</li>"
            for item in report.get("visible_observations", [])
        )
        render_html(
            f"""
            <div class="rl-card rl-stagger" data-rl-reveal="1" style="--stagger-index: 2;">
                <div class="rl-card-title">
                    <span style="display:flex;align-items:center;gap:0.4rem;">{get_icon("eye")} Confirmed Visible Observations (Photo)</span>
                    <span class="rl-badge beginner">Directly Observed</span>
                </div>
                <ul style="margin:0.4rem 0 0 1.1rem;padding:0;font-size:0.9rem;color:#E2E8F0;">
                    {obs_items}
                </ul>
            </div>
            """
        )

    with fault_col:
        faults_html = ""
        for fault in report.get("unconfirmed_faults", []):
            faults_html += f"""
            <div style="padding:0.65rem 0.8rem;border-radius:12px;background:rgba(7,16,38,0.72);border:1px solid rgba(56,189,248,0.2);margin-bottom:0.55rem;">
                <div style="display:flex;justify-content:space-between;align-items:center;gap:0.4rem;flex-wrap:wrap;">
                    <strong style="font-size:0.89rem;color:#FFFFFF;">{escape(fault.get('category', 'Possible Fault'))}</strong>
                    <span class="rl-badge advanced">Confidence: {escape(fault.get('confidence', 'Uncertain'))}</span>
                </div>
                <div class="rl-muted" style="font-size:0.82rem;margin-top:0.28rem;">
                    <em>Uncertainty note:</em> {escape(fault.get('uncertainty_note', ''))}
                </div>
            </div>
            """
        render_html(
            f"""
            <div class="rl-card rl-stagger" data-rl-reveal="1" style="--stagger-index: 3;">
                <div class="rl-card-title">
                    <span style="display:flex;align-items:center;gap:0.4rem;">{get_icon("cpu")} Unconfirmed Internal Faults</span>
                    <span class="rl-badge advanced">Hypotheses Only</span>
                </div>
                {faults_html}
            </div>
            """
        )

    # 4. Recommended Additional Checks + Repair Option & Cost Estimate
    chk_col, rep_col = st.columns(2, gap="large")
    with chk_col:
        checks_html = "".join(
            f"<li style='margin-bottom:0.4rem;'>{escape(c)}</li>"
            for c in report.get("recommended_checks", [])
        )
        render_html(
            f"""
            <div class="rl-card rl-stagger" data-rl-reveal="1" style="--stagger-index: 4;">
                <div class="rl-card-title">
                    <span>Recommended Pre-Confirmation Checks</span>
                    <span class="rl-badge intermediate">Before Ordering Parts</span>
                </div>
                <ol style="margin:0.4rem 0 0 1.15rem;padding:0;font-size:0.9rem;color:#E2E8F0;">
                    {checks_html}
                </ol>
            </div>
            """
        )

    with rep_col:
        req_parts_html = "".join(
            f"<li style='margin-bottom:0.28rem;'>{escape(p)}</li>"
            for p in repair_opt.get("required_parts", [])
        ) or "<li>Diagnostic bench inspection required before parts selection</li>"
        render_html(
            f"""
            <div class="rl-card rl-stagger" data-rl-reveal="1" style="--stagger-index: 5;">
                <div class="rl-card-title">
                    <span style="display:flex;align-items:center;gap:0.4rem;">{get_icon("wrench")} Repair Option & Cost Estimate</span>
                    {skill_badge_html(skill_level)}
                </div>
                <div style="font-weight:700;font-size:0.95rem;color:#FFFFFF;margin-bottom:0.4rem;">
                    {escape(repair_opt.get('title', 'N/A'))}
                </div>
                <div style="padding:0.6rem 0.8rem;border-radius:12px;background:rgba(16,185,129,0.14);border:1px solid rgba(16,185,129,0.45);margin-bottom:0.55rem;">
                    <div style="font-weight:800;color:#6EE7B7;font-size:0.96rem;">
                        {escape(repair_opt.get('cost_label', 'N/A'))}
                    </div>
                    <div class="rl-subtle" style="color:#A7F3D0;">
                        Source: {escape(repair_opt.get('cost_source', 'N/A'))} • Date Checked: {escape(repair_opt.get('date_checked', 'N/A'))}
                    </div>
                </div>
                <div style="font-size:0.84rem;font-weight:700;color:#FFFFFF;margin-bottom:0.2rem;">Candidate Required Parts:</div>
                <ul style="margin:0 0 0 1.1rem;padding:0;font-size:0.86rem;color:#CBD5E1;">
                    {req_parts_html}
                </ul>
            </div>
            """
        )

    # 5. Resource Matches with explicit compatibility statuses
    matches = report.get("resource_matches", [])
    if matches:
        render_html(
            """
            <div class="rl-card rl-stagger" data-rl-reveal="1" style="--stagger-index: 6;">
                <div class="rl-card-title">
                    <span>Matched Replacement Parts & Compatibility Status</span>
                    <span class="rl-subtle">Statuses: verified • likely • unknown • incompatible</span>
                </div>
            </div>
            """
        )
        m_cols = st.columns(min(3, len(matches)))
        for idx, part in enumerate(matches):
            with m_cols[idx % len(m_cols)]:
                compat_html = compatibility_badge_html(part.get("compatibility_status", "unknown"))
                render_html(
                    f"""
                    <div class="rl-card rl-stagger" data-rl-reveal="1" style="--stagger-index: {idx + 6};">
                        <div style="margin-bottom:0.45rem;">{compat_html}</div>
                        <div style="font-weight:700;font-size:0.9rem;color:#FFFFFF;margin-bottom:0.25rem;">
                            {escape(part.get('name', 'Part'))}
                        </div>
                        <div class="rl-subtle" style="margin-bottom:0.35rem;">
                            SKU: <span class="rl-mono">{escape(part.get('part_id', 'N/A'))}</span> • {escape(part.get('supplier', 'Supplier'))}
                        </div>
                        <div style="font-size:0.86rem;font-weight:700;color:#6EE7B7;margin-bottom:0.25rem;">
                            Est. ${part.get('cost_min_usd', 0):.0f}–${part.get('cost_max_usd', 0):.0f} USD • {escape(part.get('availability', 'Check'))}
                        </div>
                        <div class="rl-subtle" style="margin-bottom:0.3rem;">
                            Source: {escape(part.get('source', ''))} (Checked {escape(part.get('date_checked', ''))})
                        </div>
                        <div class="rl-muted" style="font-size:0.8rem;">
                            <strong>Note:</strong> {escape(part.get('hazard_note', ''))}
                        </div>
                    </div>
                    """
                )

    # 6. Interactive Repair vs. Reuse vs. Recycle Plotly Chart
    render_cost_carbon_chart(report.get("comparison", []), report.get("methodology"))

    # 7. Next Steps & Supporting Citations
    next_col, cite_col = st.columns(2, gap="large")
    with next_col:
        steps_html = "".join(f"<li style='margin-bottom:0.38rem;'>{escape(s)}</li>" for s in report.get("next_steps", []))
        render_html(
            f"""
            <div class="rl-card rl-stagger" data-rl-reveal="1" style="--stagger-index: 7;">
                <div class="rl-card-title"><span>Recommended Next Steps</span></div>
                <ol style="margin:0.35rem 0 0 1.15rem;padding:0;font-size:0.9rem;color:#E2E8F0;">
                    {steps_html}
                </ol>
            </div>
            """
        )

    with cite_col:
        cites_html = "".join(
            f"<li style='margin-bottom:0.42rem;'><strong>{escape(c.get('title', ''))}</strong> — "
            f"<span class='rl-muted'>{escape(c.get('ref', ''))}</span> "
            f"(<a style='color:#00E5FF;' href='{escape(c.get('url', '#'))}' target='_blank'>Reference</a>)</li>"
            for c in report.get("citations", [])
        )
        render_html(
            f"""
            <div class="rl-card rl-stagger" data-rl-reveal="1" style="--stagger-index: 8;">
                <div class="rl-card-title"><span>Supporting Citations & Standards</span></div>
                <ul style="margin:0.35rem 0 0 1.1rem;padding:0;font-size:0.86rem;color:#E2E8F0;">
                    {cites_html}
                </ul>
            </div>
            """
        )

    # 8. Technician Intake PDF & QR Export Controls
    render_html(
        """
        <div class="rl-card rl-stagger" data-rl-reveal="1" style="--stagger-index: 9;">
            <div class="rl-card-title">
                <span>Technician Intake Handoff Exports</span>
                <span class="rl-badge intermediate">1-Page PDF & Scannable QR</span>
            </div>
            <p class="rl-muted" style="margin-bottom:0;">
                Share a structured 1-page technician intake brief and QR payload with a certified local repair shop.
            </p>
        </div>
        """
    )

    exp_col1, exp_col2 = st.columns([1.2, 1.0], gap="large")
    pdf_bytes, pdf_mock = client.export_pdf(report)
    qr_bytes, qr_mock = client.export_qr(report)
    aid = report.get("analysis_id", "assessment")

    with exp_col1:
        st.download_button(
            label="Download 1-Page Technician Intake PDF",
            data=pdf_bytes,
            file_name=f"RepairLoop_{aid}_Intake.pdf",
            mime="application/pdf",
            type="primary",
            width="stretch",
        )
        st.caption(
            f"PDF source: {'Local fallback generator (GET /api/v1/export/pdf offline)' if pdf_mock else 'FastAPI GET /api/v1/export/pdf'}"
        )

    with exp_col2:
        qr_img_col, qr_btn_col = st.columns([0.8, 1.4])
        with qr_img_col:
            st.image(qr_bytes, caption=f"QR • {aid}", width=130)
        with qr_btn_col:
            st.download_button(
                label="Download Technician Handoff QR (PNG)",
                data=qr_bytes,
                file_name=f"RepairLoop_{aid}_QR.png",
                mime="image/png",
                width="stretch",
            )
            st.caption(
                f"QR source: {'Local generator (GET /api/v1/export/qr offline)' if qr_mock else 'FastAPI GET /api/v1/export/qr'}"
            )


def _render_dashboard_standby() -> None:
    """Render an anchorable AI Dashboard standby panel before an assessment is submitted."""
    render_html(
        """
        <div id="rl-sec-dashboard" class="rl-section-anchor"></div>
        <div class="rl-card" data-rl-reveal="1">
            <div class="rl-card-title">
                <span>AI Diagnostic & Sustainability Dashboard</span>
                <span class="rl-badge intermediate">Awaiting Device Submission</span>
            </div>
            <p class="rl-muted" style="margin-bottom:0;">
                Submit an image and symptom description in the Optical Intake section above (or select a Quick-Load Demo Scenario)
                to populate the live AI Diagnosis KPIs, safety guardrails, Repair vs. Reuse vs. Recycle analytics, and 1-page technician PDF/QR exports.
            </p>
        </div>
        """
    )


def main() -> None:
    _init_session_state()
    inject_global_styles()
    mount_3d_ai_core(compact_mode=False)

    probe_client = RepairLoopAPIClient(base_url=st.session_state["api_base_url"])
    backend_online = probe_client.check_health()

    client = _render_sidebar(backend_online)
    render_navbar(active_page="assessment", backend_online=backend_online)
    render_cinematic_hero()

    render_hero_banner(
        eyebrow="3D Neural Circular Intelligence Engine",
        title="REPAIRLOOP AI",
        tagline="Intelligent Device Repair. Sustainable Future.",
        subtitle="AI-powered diagnostics helping you repair smarter, reuse better, and recycle responsibly.",
        metrics=[
            ("3D AI Core", "Scroll-Reactive Neural Sphere"),
            ("6-Agent Pipeline", "Parallel Specialist Routing"),
            ("Safety-First", "Thermal & Electrical Guardrails"),
            ("CO₂e + Cost", "Repair • Reuse • Recycle Model"),
        ],
        show_ctas=True,
        compact=False,
    )

    intake_submission = render_intake_form()

    if intake_submission is not None:
        st.session_state["last_intake"] = intake_submission
        st.session_state["clarification_answers"] = {}
        st.session_state["uncertainty_dismissed"] = False
        report = _run_orchestrated_analysis(client, intake_submission, clarifications=None)
        st.session_state["current_report"] = report
        _save_to_history(report)
        if report.get("needs_clarification"):
            st.session_state["show_uncertainty_dialog"] = True

    elif st.session_state.get("rerun_with_clarification") and st.session_state.get("last_intake"):
        st.session_state["rerun_with_clarification"] = False
        report = _run_orchestrated_analysis(
            client,
            st.session_state["last_intake"],
            clarifications=st.session_state.get("clarification_answers", {}),
        )
        st.session_state["current_report"] = report
        _save_to_history(report)

    current_report = st.session_state.get("current_report")
    if current_report:
        if st.session_state.get("show_uncertainty_dialog"):
            open_uncertainty_dialog(current_report)
        _render_structured_report(current_report, client)
    else:
        _render_dashboard_standby()
        render_responsible_ai_disclaimer()


if __name__ == "__main__":
    main()
