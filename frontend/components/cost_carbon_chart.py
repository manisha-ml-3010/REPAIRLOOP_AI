"""Futuristic dark-glass Plotly visualizer comparing Repair vs. Reuse vs. Recycle."""

from __future__ import annotations

from html import escape
from typing import Any
import plotly.graph_objects as go
import streamlit as st

from assets.animations import render_html


_PATHWAY_COLORS = {
    "Repair": "#14F1D9",
    "Reuse": "#3B82F6",
    "Recycle": "#F59E0B",
}

_PANEL_SUBTITLES = {
    "Repair": "Cost & Environmental Impact",
    "Reuse": "Reusability & Resource Efficiency",
    "Recycle": "Material Recovery & Sustainability",
}


def render_cost_carbon_chart(
    comparison: list[dict[str, Any]],
    methodology: dict[str, Any] | None = None,
) -> None:
    """
    Render three futuristic Repair / Reuse / Recycle panels and an interactive dark-glass
    Plotly comparison chart using exact backend/report values.
    """
    if not comparison:
        st.info("No Repair vs. Reuse vs. Recycle comparison data available.")
        return

    render_html(
        """
        <div class="rl-card rl-stagger" data-rl-reveal="1" style="--stagger-index: 4;">
            <div class="rl-card-title">
                <span>Repair vs. Reuse vs. Recycle Decision Matrix</span>
                <span class="rl-badge intermediate">Live Circular Trade-Offs</span>
            </div>
            <p class="rl-muted" style="margin-bottom:0;">
                Compare financial cost, avoided carbon emissions (kg CO₂e), and hardware mass diverted using the exact metrics calculated for this assessment.
            </p>
        </div>
        """
    )

    # Three futuristic interactive pathway panels
    p_cols = st.columns(3, gap="medium")
    for idx, (col, row) in enumerate(zip(p_cols, comparison)):
        p_name = row["pathway"]
        badge_cls = "beginner" if p_name == "Repair" else ("intermediate" if p_name == "Reuse" else "advanced")
        subtitle = _PANEL_SUBTITLES.get(p_name, "Circular Pathway")
        co2_val = float(row.get("co2_saved_kg", 0.0))
        cost_lbl = str(row.get("cost_range_label", f"${row.get('estimated_cost_usd', 0):.0f}"))
        ewaste_g = row.get("ewaste_diverted_g", 0)
        lifespan = float(row.get("lifespan_extension_years", 0.0))

        with col:
            render_html(
                f"""
                <div class="rl-card rl-stagger" data-rl-reveal="1" style="--stagger-index: {idx};">
                    <div class="rl-card-title">
                        <span>{escape(p_name.upper())}</span>
                        <span class="rl-badge {badge_cls}">{co2_val:.0f} kg CO₂e Saved</span>
                    </div>
                    <div class="rl-subtle" style="text-transform:uppercase;letter-spacing:0.05em;margin-bottom:0.45rem;">
                        {escape(subtitle)}
                    </div>
                    <div style="font-size:0.9rem;font-weight:700;color:#FFFFFF;margin-bottom:0.3rem;">
                        Cost: {escape(cost_lbl)}
                    </div>
                    <div class="rl-subtle" style="margin-bottom:0.45rem;">
                        Diverted: {ewaste_g} g • +{lifespan:.1f} yr lifespan
                    </div>
                    <div class="rl-muted" style="font-size:0.83rem;">{escape(str(row.get('summary', '')))}</div>
                </div>
                """
            )

    ctrl_col1, ctrl_col2 = st.columns([1.25, 1.0])
    with ctrl_col1:
        scenario_focus = st.radio(
            "Highlight Scenario (Smooth Transition)",
            options=["All Pathways", "Repair", "Reuse", "Recycle"],
            horizontal=True,
            key="rl_chart_scenario_focus",
        )
    with ctrl_col2:
        view_mode = st.selectbox(
            "Chart Perspective",
            options=[
                "Side-by-Side Cost vs. CO₂e Saved",
                "Animated Trade-Off Bubble (Cost vs. Carbon vs. Lifespan)",
                "E-Waste Diverted (grams)",
            ],
            key="rl_chart_view_mode",
        )

    pathways = [row["pathway"] for row in comparison]
    costs = [float(row["estimated_cost_usd"]) for row in comparison]
    co2s = [float(row["co2_saved_kg"]) for row in comparison]
    ewastes = [float(row["ewaste_diverted_g"]) for row in comparison]
    lifespans = [float(row.get("lifespan_extension_years", 0.0)) for row in comparison]

    def _opacity_for(p: str) -> float:
        return 1.0 if scenario_focus in ("All Pathways", p) else 0.25

    opacities = [_opacity_for(p) for p in pathways]
    colors = [_PATHWAY_COLORS.get(p, "#7DD3FC") for p in pathways]

    base_layout = dict(
        paper_bgcolor="rgba(7, 16, 39, 0.45)",
        plot_bgcolor="rgba(6, 15, 36, 0.72)",
        font=dict(color="#E2E8F0", family="Inter, sans-serif"),
        margin=dict(t=60, b=40, l=45, r=24),
        transition={"duration": 550, "easing": "cubic-in-out"},
    )

    try:
        if view_mode == "Side-by-Side Cost vs. CO₂e Saved":
            fig = go.Figure()
            fig.add_trace(
                go.Bar(
                    name="Estimated Cost ($ USD)",
                    x=pathways,
                    y=costs,
                    text=[f"${c:.0f}" for c in costs],
                    textposition="outside",
                    marker=dict(
                        color=["rgba(148, 163, 184, 0.85)" if op == 1.0 else "rgba(148, 163, 184, 0.22)" for op in opacities],
                        line=dict(width=1.4, color="#7DD3FC"),
                    ),
                    hovertemplate="<b>%{x}</b><br>Estimated Cost: $%{y:.0f} USD<extra></extra>",
                )
            )
            fig.add_trace(
                go.Bar(
                    name="CO₂e Saved (kg CO₂e)",
                    x=pathways,
                    y=co2s,
                    text=[f"{v:.0f} kg" for v in co2s],
                    textposition="outside",
                    marker=dict(color=colors, opacity=opacities),
                    hovertemplate="<b>%{x}</b><br>Avoided Emissions: %{y:.1f} kg CO₂e<extra></extra>",
                )
            )
            fig.update_layout(
                **base_layout,
                barmode="group",
                title=f"Estimated Cost ($ USD) vs. Carbon Avoided (kg CO₂e) — {scenario_focus}",
                yaxis_title="Value ($ USD / kg CO₂e)",
                height=400,
                legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
            )
            fig.update_yaxes(gridcolor="rgba(56, 189, 248, 0.14)", zerolinecolor="rgba(148, 163, 184, 0.25)")

        elif view_mode == "Animated Trade-Off Bubble (Cost vs. Carbon vs. Lifespan)":
            frames = []
            for focus_idx, p_name in enumerate(pathways):
                frame_opacities = [1.0 if i == focus_idx else 0.3 for i in range(len(pathways))]
                frame_sizes = [max(26, (ls + 1.0) * 18) if i == focus_idx else max(18, (ls + 1.0) * 13) for i, ls in enumerate(lifespans)]
                frames.append(
                    go.Frame(
                        name=p_name,
                        data=[
                            go.Scatter(
                                x=costs,
                                y=co2s,
                                mode="markers+text",
                                text=[f"{p}<br>+{ls:.1f} yr" for p, ls in zip(pathways, lifespans)],
                                textposition="top center",
                                marker=dict(
                                    size=frame_sizes,
                                    color=colors,
                                    opacity=frame_opacities,
                                    line=dict(width=2, color="#FFFFFF"),
                                ),
                            )
                        ],
                    )
                )

            fig = go.Figure(
                data=[
                    go.Scatter(
                        x=costs,
                        y=co2s,
                        mode="markers+text",
                        text=[f"{p}<br>+{ls:.1f} yr" for p, ls in zip(pathways, lifespans)],
                        textposition="top center",
                        marker=dict(
                            size=[max(22, (ls + 1.0) * 16) for ls in lifespans],
                            color=colors,
                            opacity=opacities,
                            line=dict(width=2, color="#FFFFFF"),
                        ),
                        customdata=list(zip(ewastes, lifespans)),
                        hovertemplate=(
                            "<b>%{text}</b><br>Cost: $%{x:.0f} USD<br>"
                            "CO₂e Saved: %{y:.1f} kg<br>"
                            "E-Waste Diverted: %{customdata[0]:.0f} g<extra></extra>"
                        ),
                    )
                ],
                frames=frames,
            )
            fig.update_layout(
                **base_layout,
                title="Circular Value Frontier (Top-Left = Low Cost, High CO₂e Saved)",
                xaxis_title="Estimated Out-of-Pocket Cost ($ USD)",
                yaxis_title="Avoided Emissions (kg CO₂e)",
                height=420,
                updatemenus=[
                    {
                        "type": "buttons",
                        "showactive": False,
                        "x": 0.0,
                        "y": 1.15,
                        "bgcolor": "rgba(15, 29, 64, 0.85)",
                        "font": {"color": "#00E5FF"},
                        "buttons": [
                            {
                                "label": "▶ Animate Pathways",
                                "method": "animate",
                                "args": [None, {"frame": {"duration": 850, "redraw": True}, "transition": {"duration": 450}}],
                            }
                        ],
                    }
                ],
            )
            fig.update_xaxes(gridcolor="rgba(56, 189, 248, 0.14)", zerolinecolor="rgba(148, 163, 184, 0.25)")
            fig.update_yaxes(gridcolor="rgba(56, 189, 248, 0.14)", zerolinecolor="rgba(148, 163, 184, 0.25)")

        else:
            fig = go.Figure(
                data=[
                    go.Bar(
                        x=pathways,
                        y=ewastes,
                        text=[f"{e:.0f} g" for e in ewastes],
                        textposition="outside",
                        marker=dict(color=colors, opacity=opacities),
                        hovertemplate="<b>%{x}</b><br>Hardware Diverted: %{y:.0f} g<extra></extra>",
                    )
                ]
            )
            fig.update_layout(
                **base_layout,
                title=f"Hardware Mass Diverted from Landfill (grams) — {scenario_focus}",
                yaxis_title="Mass Diverted (g)",
                height=380,
            )
            fig.update_yaxes(gridcolor="rgba(56, 189, 248, 0.14)")

        st.plotly_chart(fig, width="stretch")
    except Exception:
        import pandas as pd

        df = pd.DataFrame(
            {
                "Pathway": pathways,
                "Estimated Cost ($ USD)": costs,
                "CO2e Saved (kg)": co2s,
            }
        ).set_index("Pathway")
        st.bar_chart(df)

    if methodology:
        with st.expander("Methodology, Units & Model Assumptions", expanded=False):
            units = methodology.get("units", {})
            st.markdown(
                f"**Units:** Cost in `{units.get('cost', 'USD ($)')}` • Carbon in `{units.get('carbon', 'kg CO₂e')}` • Mass in `{units.get('ewaste', 'grams (g)')}`"
            )
            for item in methodology.get("assumptions", []):
                st.markdown(f"- {item}")
