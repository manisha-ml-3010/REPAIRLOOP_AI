"""Futuristic animated history view of previous analyses and saved assessments."""

from __future__ import annotations

from html import escape
import os
import streamlit as st

from assets.animations import inject_global_styles, render_hero_banner, render_html, render_navbar
from assets.three_scene import mount_3d_ai_core
from components.hazard_badges import render_responsible_ai_disclaimer, skill_badge_html
from utils.api_client import RepairLoopAPIClient
from utils.mock_data import SEEDED_HISTORY, build_mock_report


st.set_page_config(
    page_title="Assessment History | RepairLoop AI",
    page_icon="🗂️",
    layout="wide",
)


def main() -> None:
    inject_global_styles()
    mount_3d_ai_core(compact_mode=True)

    if "api_base_url" not in st.session_state:
        st.session_state["api_base_url"] = os.getenv("REPAIRLOOP_API_URL", "http://localhost:8000")
    if "analysis_history" not in st.session_state:
        st.session_state["analysis_history"] = list(SEEDED_HISTORY)
    if "full_reports_by_id" not in st.session_state:
        st.session_state["full_reports_by_id"] = {}

    client = RepairLoopAPIClient(base_url=st.session_state["api_base_url"])
    backend_online = client.check_health()

    render_navbar(active_page="history", backend_online=backend_online)
    render_hero_banner(
        eyebrow="Circular Assessment Ledger",
        title="Assessment History & Saved Reports",
        tagline="Trace every device triage, sustainability impact score, and technician handoff.",
        subtitle="Review past smartphone and laptop triage sessions, reopen full reports, or download technician handoff exports.",
        metrics=[
            (str(len(st.session_state["analysis_history"])), "Recorded Assessments"),
            (
                f"{sum(float(x.get('co2_saved_kg', 0)) for x in st.session_state['analysis_history']):.0f} kg",
                "Total Potential CO₂e Saved",
            ),
            (
                str(sum(1 for x in st.session_state["analysis_history"] if "Repair" in str(x.get("recommended_action", "")))),
                "Repair-Recommended Cases",
            ),
        ],
        compact=True,
    )

    history = st.session_state["analysis_history"]

    f_col1, f_col2, f_col3 = st.columns([1.4, 1.0, 1.0])
    with f_col1:
        search_q = st.text_input("Search by model, ID, or symptom", placeholder="e.g., iPhone 13, XPS, RL-2026...")
    with f_col2:
        cat_filter = st.selectbox("Category", options=["All", "Smartphones", "Laptops"])
    with f_col3:
        action_filter = st.selectbox("Recommended Pathway", options=["All", "Repair", "Reuse", "Recycle"])

    filtered = []
    for item in history:
        if cat_filter != "All" and item.get("category") != cat_filter:
            continue
        if action_filter != "All" and action_filter.lower() not in str(item.get("recommended_action", "")).lower():
            continue
        if search_q.strip():
            q = search_q.strip().lower()
            blob = f"{item.get('analysis_id', '')} {item.get('brand_model', '')} {item.get('symptoms', '')}".lower()
            if q not in blob:
                continue
        filtered.append(item)

    if not filtered:
        st.info("No saved assessments match your current filters.")
        render_responsible_ai_disclaimer()
        return

    for idx, item in enumerate(filtered):
        aid = item.get("analysis_id", "N/A")
        hazards = item.get("hazard_alerts", [])
        hazard_pill = ""
        if hazards:
            sev = hazards[0].get("severity", "caution")
            hazard_pill = (
                f"<span class='rl-badge {'pro-only' if sev == 'critical' else 'advanced'}'>"
                f"⚠ {escape(hazards[0].get('title', 'Safety Caution'))}</span>"
            )

        render_html(
            f"""
            <div class="rl-card rl-stagger" data-rl-reveal="1" style="--stagger-index: {idx};">
                <div class="rl-card-title">
                    <span>{escape(item.get('brand_model', 'Unspecified'))} • <span class="rl-mono">{escape(aid)}</span></span>
                    <div style="display:flex;gap:0.45rem;flex-wrap:wrap;align-items:center;">
                        {hazard_pill}
                        <span class="rl-badge beginner">● {escape(item.get('recommended_action', 'Repair'))}</span>
                    </div>
                </div>
                <div style="display:flex;gap:1rem;flex-wrap:wrap;font-size:0.86rem;color:#E2E8F0;margin-bottom:0.45rem;">
                    <span><strong>Category:</strong> {escape(item.get('category', ''))}</span>
                    <span><strong>Date:</strong> {escape(item.get('created_at', ''))}</span>
                    <span><strong>Est. Cost:</strong> {escape(item.get('estimated_cost_range', 'N/A'))}</span>
                    <span><strong>CO₂e Avoided:</strong> {float(item.get('co2_saved_kg', 0)):.0f} kg</span>
                </div>
                <p class="rl-muted" style="margin-bottom:0.55rem;">{escape(item.get('symptoms', ''))}</p>
                <div>{skill_badge_html(item.get('skill_level', 'Intermediate DIY'))}</div>
            </div>
            """
        )

        act_col1, act_col2, act_col3, _ = st.columns([1.2, 1.2, 1.0, 1.8])
        full_report = st.session_state["full_reports_by_id"].get(aid) or build_mock_report(
            category=item.get("category", "Smartphones"),
            brand_model=item.get("brand_model", ""),
            symptoms=item.get("symptoms", ""),
        )
        full_report["analysis_id"] = aid

        with act_col1:
            if st.button("Open Full Report", key=f"open_{aid}_{idx}", width="stretch"):
                st.session_state["current_report"] = full_report
                st.switch_page("app.py")

        with act_col2:
            pdf_bytes, _ = client.export_pdf(full_report)
            st.download_button(
                "Export Intake PDF",
                data=pdf_bytes,
                file_name=f"RepairLoop_{aid}_Intake.pdf",
                mime="application/pdf",
                key=f"pdf_{aid}_{idx}",
                width="stretch",
            )

        with act_col3:
            if st.button("Remove", key=f"del_{aid}_{idx}", width="stretch"):
                st.session_state["analysis_history"] = [
                    x for x in st.session_state["analysis_history"] if x.get("analysis_id") != aid
                ]
                st.rerun()

    render_responsible_ai_disclaimer()


if __name__ == "__main__":
    main()
