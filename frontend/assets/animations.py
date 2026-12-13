"""CSS injection, floating glass navigation, 3D AI Core hero, pipeline stepper, and scroll helpers."""

from __future__ import annotations

from html import escape
from pathlib import Path
import time
from typing import Callable, Any
import streamlit as st

from assets.icons import get_icon

_CSS_PATH = Path(__file__).resolve().parent / "styles.css"

PIPELINE_STAGES = [
    {"key": "user_input", "label": "User Input", "sub": "Photo, category & symptoms"},
    {"key": "orchestrator", "label": "Master Orchestrator", "sub": "Routing & safety gate"},
    {"key": "diagnosis", "label": "Diagnosis Agent", "sub": "Visual vs. unconfirmed faults"},
    {
        "key": "parallel_trio",
        "label": "Parallel Specialists",
        "sub": "Repairability • Resource • Sustainability",
        "parallel": [
            {"key": "repairability", "label": "Repairability", "sub": "DIY skill & checks"},
            {"key": "resource", "label": "Resource", "sub": "Parts & teardown guides"},
            {"key": "sustainability", "label": "Sustainability", "sub": "Cost & CO₂e model"},
        ],
    },
    {"key": "decision", "label": "Decision Agent", "sub": "Repair vs. Reuse vs. Recycle"},
    {"key": "report", "label": "Final Report", "sub": "Structured assessment & export"},
]


def clean_html(raw_html: str) -> str:
    """Strip leading indentation and blank lines so CommonMark never parses HTML as a code block."""
    return "\n".join(line.lstrip() for line in raw_html.splitlines() if line.strip())


def render_html(raw_html: str) -> None:
    """Render raw HTML reliably in Streamlit without Markdown indented-code-block interference."""
    st.markdown(clean_html(raw_html), unsafe_allow_html=True)


def inject_global_styles() -> None:
    """Load and inject futuristic dark-navy glassmorphism CSS into the active Streamlit page."""
    css = _CSS_PATH.read_text(encoding="utf-8")
    st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)


def render_navbar(active_page: str, backend_online: bool) -> None:
    """Render a transparent floating glassmorphic navigation bar with active highlighting."""
    mode_cls = "live" if backend_online else "demo"
    mode_label = "FastAPI AI Core Online" if backend_online else "Standalone Demo Mode"

    home_active = "active" if active_page == "assessment" else ""
    hist_active = "active" if active_page == "history" else ""
    kb_active = "active" if active_page == "kb" else ""

    if active_page == "assessment":
        section_pills = f"""
            <a class="rl-nav-pill {home_active}" data-section-target="rl-sec-home"
               href="#rl-sec-home" onclick="if(window.parent.__repairloopScrollTo){{window.parent.__repairloopScrollTo('rl-sec-home');return false;}}">
               Home
            </a>
            <a class="rl-nav-pill" data-section-target="rl-sec-analyze"
               href="#rl-sec-analyze" onclick="if(window.parent.__repairloopScrollTo){{window.parent.__repairloopScrollTo('rl-sec-analyze');return false;}}">
               Analyze Device
            </a>
            <a class="rl-nav-pill" data-section-target="rl-sec-dashboard"
               href="#rl-sec-dashboard" onclick="if(window.parent.__repairloopScrollTo){{window.parent.__repairloopScrollTo('rl-sec-dashboard');return false;}}">
               Dashboard
            </a>
        """
    else:
        section_pills = f"""
            <span class="rl-nav-pill {home_active}">Home</span>
            <span class="rl-nav-pill">Analyze Device</span>
            <span class="rl-nav-pill">Dashboard</span>
        """

    render_html(
        f"""
        <nav class="rl-floating-nav" aria-label="Primary Navigation">
            <div class="rl-brand">
                <span class="rl-brand-badge">{get_icon("leaf_loop")}</span>
                <div>
                    <div style="line-height:1.1;">REPAIRLOOP AI</div>
                    <div class="rl-subtle" style="font-size:0.7rem;font-weight:500;">Circular Device Intelligence</div>
                </div>
            </div>
            <div class="rl-nav-links">
                {section_pills}
                <span class="rl-nav-pill {hist_active}">History</span>
                <span class="rl-nav-pill {kb_active}">Knowledge Base</span>
            </div>
            <div class="rl-status-pill {mode_cls}">
                <span class="rl-status-dot"></span>
                <span>{escape(mode_label)}</span>
            </div>
        </nav>
        """
    )

    # Native Streamlit multipage links (preserves session_state cleanly across pages)
    nav_cols = st.columns([1.2, 1.0, 1.3, 2.5])
    nav_targets = [
        ("app.py", "Home & Analyzer", "💠", active_page == "assessment"),
        ("pages/1_History.py", "History", "🗂️", active_page == "history"),
        ("pages/2_Knowledge_Base.py", "Knowledge Base", "🛠️", active_page == "kb"),
    ]
    for col, (target, label, icon, is_current) in zip(nav_cols[:3], nav_targets):
        with col:
            try:
                st.page_link(target, label=label, icon=icon, disabled=is_current)
            except Exception:
                st.button(f"{icon} {label}", disabled=is_current, width="stretch", key=f"nav_fallback_{target}")


def render_hero_banner(
    eyebrow: str,
    title: str,
    subtitle: str,
    metrics: list[tuple[str, str]] | None = None,
    tagline: str | None = None,
    show_ctas: bool = False,
    compact: bool = False,
) -> None:
    """Render the futuristic 3D AI Core hero glass overlay (full-screen or compact subpage mode)."""
    metrics_html = ""
    if metrics:
        cards = "".join(
            f"""
            <div class="rl-hero-metric">
                <div class="rl-hero-metric-val">{escape(val)}</div>
                <div class="rl-hero-metric-lbl">{escape(lbl)}</div>
            </div>
            """
            for val, lbl in metrics
        )
        metrics_html = f'<div class="rl-hero-metrics">{cards}</div>'

    tagline_html = f'<div class="rl-hero-tagline">{escape(tagline)}</div>' if tagline else ""
    ctas_html = ""
    scroll_cue_html = ""
    if show_ctas:
        ctas_html = """
        <div class="rl-hero-cta-row">
            <a class="rl-cta-primary" href="#rl-sec-analyze"
               onclick="if(window.parent.__repairloopScrollTo){window.parent.__repairloopScrollTo('rl-sec-analyze');return false;}">
               ⚡ Analyze Your Device
            </a>
            <a class="rl-cta-secondary" href="#rl-sec-dashboard"
               onclick="if(window.parent.__repairloopScrollTo){window.parent.__repairloopScrollTo('rl-sec-dashboard');return false;}">
               📊 Explore Dashboard
            </a>
        </div>
        """
        scroll_cue_html = '<div class="rl-scroll-cue">↓ Scroll to orbit the 3D AI Core & reveal diagnostics</div>'

    stage_cls = "rl-hero-stage compact" if compact else "rl-hero-stage"
    render_html(
        f"""
        <div id="rl-sec-home" class="rl-section-anchor"></div>
        <section class="{stage_cls}" data-rl-reveal="1">
            <div class="rl-hero-eyebrow">{get_icon("leaf_loop")} <span>{escape(eyebrow)}</span></div>
            <h1 class="rl-hero-title">{escape(title)}</h1>
            {tagline_html}
            <p class="rl-hero-desc">{escape(subtitle)}</p>
            {ctas_html}
            {metrics_html}
            {scroll_cue_html}
        </section>
        """
    )


def _node_status(stage_idx: int, active_idx: int) -> str:
    if stage_idx < active_idx:
        return "done"
    if stage_idx == active_idx:
        return "active"
    return "pending"


def _status_icon(status: str) -> str:
    if status == "done":
        return "✓"
    if status == "active":
        return "●"
    return "○"


def render_pipeline_stepper(active_idx: int, status_message: str = "") -> str:
    """Build HTML for the multi-agent pipeline stepper (User Input → ... → Final Report)."""
    total = len(PIPELINE_STAGES)
    pct = min(100, max(6, int((active_idx / max(1, total - 1)) * 100)))
    if active_idx >= total:
        pct = 100

    nodes_html: list[str] = []
    for idx, stage in enumerate(PIPELINE_STAGES):
        state = _node_status(idx, active_idx)
        if idx > 0:
            conn_cls = "active" if idx <= active_idx else ""
            nodes_html.append(f'<div class="rl-connector {conn_cls}">→</div>')

        if "parallel" in stage:
            lanes_html = "".join(
                f"""
                <div class="rl-step-node {state}">
                    <div class="rl-step-title">{_status_icon(state)} {escape(sub['label'])}</div>
                    <div class="rl-step-sub">{escape(sub['sub'])}</div>
                </div>
                """
                for sub in stage["parallel"]
            )
            nodes_html.append(
                f"""
                <div class="rl-parallel-group {state}">
                    <div class="rl-parallel-label">⚡ Parallel Execution</div>
                    <div class="rl-parallel-lanes">{lanes_html}</div>
                </div>
                """
            )
        else:
            nodes_html.append(
                f"""
                <div class="rl-step-node {state}">
                    <div class="rl-step-title">{_status_icon(state)} {escape(stage['label'])}</div>
                    <div class="rl-step-sub">{escape(stage['sub'])}</div>
                </div>
                """
            )

    badge_text = "Completed" if active_idx >= total else f"Stage {min(active_idx + 1, total)} of {total}"
    msg_html = f'<span class="rl-muted">{escape(status_message)}</span>' if status_message else ""

    return clean_html(f"""
    <div class="rl-pipeline-wrap" data-rl-reveal="1">
        <div class="rl-pipeline-header">
            <div>
                <strong style="font-size:0.98rem;color:#FFFFFF;">Multi-Agent Assessment Pipeline</strong>
                <div style="margin-top:0.15rem;">{msg_html}</div>
            </div>
            <span class="rl-badge {'beginner' if active_idx >= total else 'intermediate'}">{escape(badge_text)}</span>
        </div>
        <div class="rl-pipeline-track">{''.join(nodes_html)}</div>
        <div class="rl-progress-bar-bg">
            <div class="rl-progress-bar-fill" style="width:{pct}%;"></div>
        </div>
    </div>
    """)


def render_skeleton_report() -> str:
    """Return HTML for animated shimmer skeleton cards while agents compute."""
    return clean_html("""
    <div class="rl-skeleton-card">
        <div class="rl-skeleton-line w-40"></div>
        <div class="rl-skeleton-line w-95"></div>
        <div class="rl-skeleton-line w-75"></div>
        <div class="rl-skeleton-line w-60"></div>
    </div>
    <div class="rl-skeleton-card">
        <div class="rl-skeleton-line w-40"></div>
        <div class="rl-skeleton-line w-95"></div>
        <div class="rl-skeleton-line w-60"></div>
    </div>
    """)


def animate_pipeline_execution(
    poll_fn: Callable[[int], tuple[int, str, Any]] | None = None,
    step_delay_s: float = 0.35,
) -> Any:
    """
    Animate the 6-stage pipeline in-place with skeleton loaders below it.
    If `poll_fn` is provided, calls `poll_fn(stage_index)` on each tick to query backend status.
    Returns the final payload returned on the final stage (if any).
    """
    stepper_slot = st.empty()
    skeleton_slot = st.empty()

    stage_messages = [
        "Validating image payload, device category, and privacy sanitization...",
        "Master Orchestrator checking safety triggers and routing specialists...",
        "Diagnosis Agent separating visible surface cues from unconfirmed internal faults...",
        "Repairability, Resource, & Sustainability Agents running concurrently...",
        "Decision Agent weighing Repair vs. Reuse vs. Recycle trade-offs...",
        "Compiling structured assessment report, citations, and export artifacts...",
    ]

    result: Any = None
    skeleton_slot.markdown(render_skeleton_report(), unsafe_allow_html=True)

    for idx, default_msg in enumerate(stage_messages):
        current_msg = default_msg
        if poll_fn is not None:
            polled_idx, polled_msg, payload = poll_fn(idx)
            if polled_msg:
                current_msg = polled_msg
            if payload is not None:
                result = payload
            display_idx = max(idx, polled_idx)
        else:
            display_idx = idx

        stepper_slot.markdown(render_pipeline_stepper(display_idx, current_msg), unsafe_allow_html=True)
        time.sleep(step_delay_s)

    stepper_slot.markdown(
        render_pipeline_stepper(len(PIPELINE_STAGES), "All specialist agents completed synthesis."),
        unsafe_allow_html=True,
    )
    skeleton_slot.empty()
    return result
