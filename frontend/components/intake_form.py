"""Device intake form component with holographic preview scanner, category selector, and privacy notice."""

from __future__ import annotations

import base64
import io
from typing import Any
from PIL import Image
import streamlit as st

from assets.animations import render_html
from assets.icons import get_icon
from utils.mock_data import SAMPLE_SCENARIOS


def _extract_image_meta(raw_bytes: bytes, filename: str) -> dict[str, Any]:
    """Read basic visual dimensions cleanly using Pillow."""
    try:
        with Image.open(io.BytesIO(raw_bytes)) as img:
            return {
                "filename": filename,
                "format": img.format or "IMAGE",
                "width": img.width,
                "height": img.height,
                "size_kb": round(len(raw_bytes) / 1024.0, 1),
            }
    except Exception:
        return {"filename": filename, "size_kb": round(len(raw_bytes) / 1024.0, 1)}


def _build_demo_placeholder_image(label: str) -> bytes:
    """Create a dark futuristic placeholder JPEG when running a one-click sample without local file upload."""
    from PIL import ImageDraw

    img = Image.new("RGB", (640, 360), color=(9, 22, 52))
    draw = ImageDraw.Draw(img)
    draw.rectangle([20, 20, 620, 340], outline=(0, 229, 255), width=3)
    draw.text((42, 54), "REPAIRLOOP AI // OPTICAL TRIAGE BUFFER", fill=(0, 229, 255))
    draw.text((42, 108), label[:64], fill=(241, 245, 249))
    draw.text((42, 162), "Upload a real JPG/PNG/WEBP photo anytime for custom inspection.", fill=(148, 163, 184))
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=88)
    return buf.getvalue()


def _render_scanning_preview(raw_bytes: bytes, caption: str) -> None:
    """Render uploaded device image inside an animated holographic scanning frame."""
    b64 = base64.b64encode(raw_bytes).decode("ascii")
    render_html(
        f"""
        <div class="rl-scanner-frame">
            <div class="rl-scanner-line"></div>
            <img src="data:image/jpeg;base64,{b64}" alt="Device preview"
                 style="width:100%;max-height:240px;object-fit:contain;border-radius:10px;display:block;background:#030816;" />
            <div class="rl-scanner-tag">
                <span>◉ OPTICAL SCAN READY: {caption}</span>
                <span>EXIF STRIPPED</span>
            </div>
        </div>
        """
    )


def render_intake_form() -> dict[str, Any] | None:
    """
    Render the glassmorphic device intake card and return submission payload when submitted, else None.
    """
    render_html(
        """
        <div id="rl-sec-analyze" class="rl-section-anchor"></div>
        <div class="rl-card rl-stagger" data-rl-reveal="1" style="--stagger-index: 0;">
            <div class="rl-card-title">
                <span>1. Device Optical Intake & Symptom Analysis</span>
                <span class="rl-badge intermediate">Smartphones & Laptops</span>
            </div>
            <p class="rl-muted" style="margin-bottom:0;">
                Select your device category, drop an exterior photo into the optical scanner, optionally specify brand/model,
                and describe observed symptoms. Missing identifiers or conflicting cues trigger an AI clarification check.
            </p>
        </div>
        """
    )

    sample_options = ["Custom Input (Upload Your Own)"] + list(SAMPLE_SCENARIOS.keys())
    selected_sample = st.selectbox(
        "Quick-Load Demo Scenario (Optional)",
        options=sample_options,
        index=0,
        help="Prefills realistic device symptoms so you can test hazard alerts, clarification dialogs, and cost/carbon curves.",
    )

    default_cat = "Smartphones"
    default_model = ""
    default_symptoms = ""
    if selected_sample != "Custom Input (Upload Your Own)":
        preset = SAMPLE_SCENARIOS[selected_sample]
        default_cat = preset["category"]
        default_model = preset["brand_model"]
        default_symptoms = preset["symptoms"]

    _PROFILE_LABELS = {
        "alex-first-time": "Profile A: Alex — First-Time User (Interaction 1)",
        "priya-returning": "Profile B: Priya — Returning User (Interaction 5+)",
        "kushal-repeat-maker": "kushal-repeat-maker (Returning DIY Profile)",
        "__custom__": "Custom User ID",
    }
    selected_profile_key = st.selectbox(
        "Hindsight Memory Profile",
        options=list(_PROFILE_LABELS.keys()),
        format_func=lambda k: _PROFILE_LABELS[k],
        index=0,
        help="Select a returning profile or fresh user ID to demonstrate Hindsight memory learning across sessions.",
    )
    if selected_profile_key == "__custom__":
        user_id = st.text_input("Custom User ID", value="guest", placeholder="e.g. demo-user-5").strip() or "guest"
    else:
        user_id = selected_profile_key

    with st.form("repairloop_intake_form", clear_on_submit=False):
        col_left, col_right = st.columns([1.05, 1.15], gap="large")

        with col_left:
            cat_options = ["Smartphones", "Laptops"]
            cat_idx = cat_options.index(default_cat) if default_cat in cat_options else 0
            category = st.radio(
                "Device Category *",
                options=cat_options,
                index=cat_idx,
                horizontal=True,
            )

            brand_model = st.text_input(
                "Brand & Model (Optional)",
                value=default_model,
                placeholder="e.g., Apple iPhone 13, Dell XPS 13 9310 (leave blank to test clarification)",
            )

            symptoms = st.text_area(
                "Symptom Description *",
                value=default_symptoms,
                height=136,
                placeholder=(
                    "Describe what happened and what you observe (e.g., back cover lifting, battery draining fast, "
                    "cracked screen corner, loose USB-C port, liquid spill...)"
                ),
            )

        with col_right:
            uploaded_file = st.file_uploader(
                "Upload Device Photo (Drag & Drop PNG, JPG, WEBP)",
                type=["png", "jpg", "jpeg", "webp"],
                accept_multiple_files=False,
                help="Capture well-lit exterior angles (screen, hinge, seams, or port). Never open a swollen device to take photos.",
            )

            if uploaded_file is not None:
                raw_bytes = uploaded_file.getvalue()
                _render_scanning_preview(raw_bytes, uploaded_file.name)
            elif selected_sample != "Custom Input (Upload Your Own)":
                preview_bytes = _build_demo_placeholder_image(selected_sample)
                _render_scanning_preview(preview_bytes, f"Demo Preset ({default_cat})")

            render_html(
                f"""
                <div class="rl-privacy-box">
                    <div style="display:flex;align-items:center;gap:0.45rem;font-weight:700;margin-bottom:0.25rem;">
                        {get_icon("lock")} <span>Privacy & Image-Retention Notice</span>
                    </div>
                    <span>
                        Uploaded photos are used solely for automated circular triage in this assessment.
                        EXIF geolocation metadata is not stored, images are not used to train third-party models,
                        and session media is retained only for your active session or exported intake report.
                    </span>
                </div>
                """
            )

        submitted = st.form_submit_button(
            "Analyze Device",
            type="primary",
            width="stretch",
        )

    if not submitted:
        return None

    if not symptoms.strip():
        st.error("Please enter a brief symptom description before running the assessment.")
        return None

    if uploaded_file is not None:
        img_bytes = uploaded_file.getvalue()
        img_name = uploaded_file.name
        img_meta = _extract_image_meta(img_bytes, img_name)
    else:
        demo_label = selected_sample if selected_sample != "Custom Input (Upload Your Own)" else f"{category} - {brand_model or 'Unspecified Model'}"
        img_bytes = _build_demo_placeholder_image(demo_label)
        img_name = "demo_sample.jpg"
        img_meta = _extract_image_meta(img_bytes, img_name)
        img_meta["is_demo_placeholder"] = True

    return {
        "user_id": user_id,
        "category": category,
        "brand_model": brand_model.strip(),
        "symptoms": symptoms.strip(),
        "image_bytes": img_bytes,
        "image_name": img_name,
        "image_meta": img_meta,
    }
