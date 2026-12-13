"""Futuristic glass-style interactive clarification & safety verification modal."""

from __future__ import annotations

from typing import Any
import streamlit as st

from assets.animations import render_html


@st.dialog("AI Clarification & Safety Verification", width="large")
def open_uncertainty_dialog(report: dict[str, Any]) -> None:
    """
    Display a futuristic glass-style modal dialog requesting missing device model identifiers
    or resolving conflicting findings. Preserves existing diagnostic uncertainty workflow.
    """
    reasons = report.get("clarification_reasons", [])
    render_html(
        """
        <div class="rl-disclaimer-box" style="margin-top:0;">
            <div style="font-weight:700;color:#00E5FF;margin-bottom:0.2rem;">
                Diagnostic Uncertainty Detected
            </div>
            <div style="font-size:0.86rem;color:#E2E8F0;">
                Answering these targeted follow-up questions helps narrow part compatibility from
                <code>unknown</code> to <code>verified</code> and confirms safe handling before teardown.
            </div>
        </div>
        """
    )

    if reasons:
        st.markdown("**Why the AI Core requested clarification:**")
        for r in reasons:
            st.markdown(f"- {r}")

    current_model = report.get("brand_model", "")
    is_missing_model = "Unverified Model" in current_model or not current_model.strip()

    with st.form("rl_uncertainty_dialog_form"):
        confirmed_model = st.text_input(
            "Exact Brand & Model / Service Tag",
            value="" if is_missing_model else current_model,
            placeholder="e.g., Samsung Galaxy S22 (SM-S901U), Lenovo ThinkPad T14 Gen 3",
        )

        col1, col2 = st.columns(2)
        with col1:
            battery_swollen = st.radio(
                "Is the battery bulging, hot, or emitting odor?",
                options=["No", "Yes", "Unsure"],
                index=0,
                horizontal=True,
            )
        with col2:
            liquid_exposure = st.radio(
                "Any liquid/moisture spill in the last 7 days?",
                options=["No", "Yes", "Unsure"],
                index=0,
                horizontal=True,
            )

        extra_notes = st.text_input(
            "Additional Behavior (Optional)",
            placeholder="e.g., fan spins briefly, charge LED blinks amber, external monitor works",
        )

        btn_col1, btn_col2 = st.columns(2)
        with btn_col1:
            apply_btn = st.form_submit_button("Continue Analysis", type="primary", width="stretch")
        with btn_col2:
            dismiss_btn = st.form_submit_button("Proceed with Higher Uncertainty", width="stretch")

    if apply_btn:
        st.session_state["clarification_answers"] = {
            "confirmed_model": confirmed_model.strip(),
            "battery_swollen": battery_swollen,
            "liquid_exposure": liquid_exposure,
            "extra_notes": extra_notes.strip(),
        }
        st.session_state["show_uncertainty_dialog"] = False
        st.session_state["rerun_with_clarification"] = True
        st.rerun()

    if dismiss_btn:
        st.session_state["show_uncertainty_dialog"] = False
        st.session_state["uncertainty_dismissed"] = True
        st.rerun()
