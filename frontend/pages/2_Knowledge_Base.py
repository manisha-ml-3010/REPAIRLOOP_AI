"""Futuristic teardown guide viewer and verified replacement parts search."""

from __future__ import annotations

from html import escape
import os
import streamlit as st

from assets.animations import inject_global_styles, render_hero_banner, render_html, render_navbar
from assets.three_scene import mount_3d_ai_core
from components.hazard_badges import (
    compatibility_badge_html,
    render_responsible_ai_disclaimer,
    skill_badge_html,
)
from utils.api_client import RepairLoopAPIClient


st.set_page_config(
    page_title="Knowledge Base | RepairLoop AI",
    page_icon="🛠️",
    layout="wide",
)


def main() -> None:
    inject_global_styles()
    mount_3d_ai_core(compact_mode=True)

    if "api_base_url" not in st.session_state:
        st.session_state["api_base_url"] = os.getenv("REPAIRLOOP_API_URL", "http://localhost:8000")

    client = RepairLoopAPIClient(base_url=st.session_state["api_base_url"])
    backend_online = client.check_health()

    render_navbar(active_page="kb", backend_online=backend_online)
    render_hero_banner(
        eyebrow="Verified Repair Knowledge & Parts Registry",
        title="Teardown Guides & Replacement Parts Explorer",
        tagline="Precision disassembly protocols paired with verified hardware fitment telemetry.",
        subtitle=(
            "Inspect step-by-step repair protocols with safety gates and search parts labeled with explicit "
            "compatibility statuses (verified, likely, unknown, incompatible)."
        ),
        metrics=[
            ("GET /resources/guides", "Interactive Teardown Walkthroughs"),
            ("GET /resources/parts", "Live Compatibility & Cost Ranges"),
            ("Safety-Gated", "Battery & ESD Prohibitions Highlighted"),
        ],
        compact=True,
    )

    tab_guides, tab_parts = st.tabs(["Interactive Teardown Guide Viewer", "Verified Replacement Parts Search"])

    with tab_guides:
        g_col1, g_col2 = st.columns([1.6, 1.0])
        with g_col1:
            guide_query = st.text_input("Search teardown guides", placeholder="e.g., iPhone 13, Dell XPS, USB-C")
        with g_col2:
            guide_cat = st.selectbox("Guide Category", options=["All", "Smartphones", "Laptops"], key="kb_guide_cat")

        guides, guides_mock = client.get_guides(query=guide_query, category=guide_cat)
        st.caption(
            f"Showing {len(guides)} guide(s) • Source: "
            f"{'Standalone mock dataset (GET /api/v1/resources/guides offline)' if guides_mock else 'FastAPI GET /api/v1/resources/guides'}"
        )

        if not guides:
            st.info("No teardown guides matched your filter.")
        else:
            guide_titles = [f"{g['title']} ({g['device_model']})" for g in guides]
            selected_title = st.selectbox("Select a Teardown Guide to Inspect", options=guide_titles)
            selected_guide = guides[guide_titles.index(selected_title)]

            if selected_guide.get("safety_critical"):
                st.error(
                    "HIGH-RISK PROTOCOL: This procedure involves lithium-ion battery handling. "
                    "Never pry, heat, or puncture swollen cells — route to a certified technician."
                )

            tools_html = "".join(f"<li>{escape(t)}</li>" for t in selected_guide.get("tools_required", []))
            render_html(
                f"""
                <div class="rl-card rl-stagger" data-rl-reveal="1" style="--stagger-index: 0;">
                    <div class="rl-card-title">
                        <span>{escape(selected_guide['title'])}</span>
                        {skill_badge_html(selected_guide.get('skill_level', 'Intermediate DIY'), selected_guide.get('estimated_time', ''))}
                    </div>
                    <div class="rl-subtle" style="margin-bottom:0.5rem;">
                        Guide ID: <span class="rl-mono">{escape(selected_guide['guide_id'])}</span> •
                        Device: {escape(selected_guide.get('device_model', ''))} •
                        Source: {escape(selected_guide.get('source', ''))} •
                        Checked: {escape(selected_guide.get('date_checked', ''))}
                    </div>
                    <div style="font-size:0.86rem;font-weight:700;color:#FFFFFF;margin-bottom:0.2rem;">Required Tools & ESD Gear:</div>
                    <ul style="margin:0 0 0 1.15rem;padding:0;font-size:0.88rem;color:#CBD5E1;">
                        {tools_html}
                    </ul>
                </div>
                """
            )

            steps = selected_guide.get("steps", [])
            if steps:
                completed_steps = st.slider(
                    "Interactive Step Progress Tracker",
                    min_value=1,
                    max_value=len(steps),
                    value=1,
                    help="Slide through each step to focus on current instructions and safety cautions.",
                )
                for idx, step in enumerate(steps):
                    is_active = step["step_no"] == completed_steps
                    border_style = "border: 1.5px solid #00E5FF; box-shadow: 0 0 26px rgba(0,229,255,0.22);" if is_active else ""
                    render_html(
                        f"""
                        <div class="rl-card rl-stagger" data-rl-reveal="1" style="--stagger-index: {idx + 1}; {border_style}">
                            <div class="rl-card-title">
                                <span>Step {step['step_no']}: {escape(step['title'])}</span>
                                <span class="rl-badge {'beginner' if is_active else 'intermediate'}">
                                    {'● Active Step' if is_active else 'Protocol Step'}
                                </span>
                            </div>
                            <p style="margin:0 0 0.5rem 0;font-size:0.91rem;color:#F1F5F9;">
                                {escape(step['instruction'])}
                            </p>
                            <div style="padding:0.52rem 0.75rem;border-radius:10px;background:rgba(69,39,10,0.62);border:1px solid rgba(251,191,36,0.45);font-size:0.84rem;color:#FEF3C7;">
                                <strong>Caution:</strong> {escape(step['caution'])}
                            </div>
                        </div>
                        """
                    )

    with tab_parts:
        p_col1, p_col2, p_col3 = st.columns([1.5, 1.0, 1.0])
        with p_col1:
            part_query = st.text_input("Search parts by name, SKU, or device model", placeholder="e.g., iPhone 13, LCD, PRT-...")
        with p_col2:
            part_cat = st.selectbox("Device Category", options=["All", "Smartphones", "Laptops"], key="kb_part_cat")
        with p_col3:
            part_status = st.selectbox(
                "Compatibility Status",
                options=["All", "verified", "likely", "unknown", "incompatible"],
                key="kb_part_status",
            )

        parts, parts_mock = client.get_parts(query=part_query, category=part_cat, status=part_status)
        st.caption(
            f"Showing {len(parts)} part(s) • Source: "
            f"{'Standalone mock dataset (GET /api/v1/resources/parts offline)' if parts_mock else 'FastAPI GET /api/v1/resources/parts'}"
        )

        if not parts:
            st.info("No replacement parts matched your search criteria.")
        else:
            for idx, part in enumerate(parts):
                compat_html = compatibility_badge_html(part.get("compatibility_status", "unknown"))
                models_str = ", ".join(part.get("compatible_models", []))
                render_html(
                    f"""
                    <div class="rl-card rl-stagger" data-rl-reveal="1" style="--stagger-index: {idx};">
                        <div class="rl-card-title">
                            <span>{escape(part.get('name', 'Part'))}</span>
                            {compat_html}
                        </div>
                        <div style="display:flex;flex-wrap:wrap;gap:0.9rem;font-size:0.86rem;color:#E2E8F0;margin-bottom:0.4rem;">
                            <span><strong>SKU:</strong> <span class="rl-mono">{escape(part.get('part_id', ''))}</span></span>
                            <span><strong>Category:</strong> {escape(part.get('category', ''))}</span>
                            <span><strong>Est. Price:</strong> ${part.get('cost_min_usd', 0):.0f}–${part.get('cost_max_usd', 0):.0f} USD</span>
                            <span><strong>Availability:</strong> {escape(part.get('availability', ''))}</span>
                        </div>
                        <div class="rl-muted" style="font-size:0.85rem;margin-bottom:0.3rem;">
                            <strong>Compatible Models:</strong> {escape(models_str)}
                        </div>
                        <div class="rl-subtle" style="margin-bottom:0.35rem;">
                            Supplier: {escape(part.get('supplier', ''))} • Source: {escape(part.get('source', ''))} • Checked: {escape(part.get('date_checked', ''))}
                        </div>
                        <div style="font-size:0.84rem;color:#FCD34D;">
                            <strong>Safety / Fitment Note:</strong> {escape(part.get('hazard_note', ''))}
                        </div>
                    </div>
                    """
                )

    render_responsible_ai_disclaimer()


if __name__ == "__main__":
    main()
