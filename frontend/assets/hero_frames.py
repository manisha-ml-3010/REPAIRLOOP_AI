"""Cinematic #0B0F17 obsidian-slate hero component powered by the local 192-frame sequence."""

from __future__ import annotations

import base64
import io
import json
from pathlib import Path
from typing import List

from PIL import Image
import streamlit as st
import streamlit.components.v1 as components

_FRAMES_DIR = Path(__file__).resolve().parents[1] / "public" / "frames"


@st.cache_data(show_spinner=False)
def _load_sampled_hero_frames(max_frames: int = 12) -> List[str]:
    """Load and resize evenly spaced hero frames from frontend/public/frames as data URIs."""
    if not _FRAMES_DIR.exists():
        return []
    files = sorted(_FRAMES_DIR.glob("ezgif-frame-*.jpg"))
    if not files:
        return []

    step = max(1, len(files) // max_frames)
    sampled = files[::step][:max_frames]
    data_uris: List[str] = []

    for path in sampled:
        try:
            with Image.open(path) as img:
                rgb = img.convert("RGB")
                rgb.thumbnail((640, 360), Image.Resampling.BILINEAR)
                buf = io.BytesIO()
                rgb.save(buf, format="JPEG", quality=68)
                b64 = base64.b64encode(buf.getvalue()).decode("ascii")
                data_uris.append(f"data:image/jpeg;base64,{b64}")
        except Exception:
            continue

    return data_uris


def render_cinematic_hero() -> None:
    """Render the #0B0F17 hero with left 45% story overlays and right-side scroll-scrubbed frames."""
    frames = _load_sampled_hero_frames(max_frames=12)
    frames_json = json.dumps(frames)

    html = f"""
    <!DOCTYPE html>
    <html>
    <head>
      <meta charset="utf-8" />
      <style>
        * {{ box-sizing: border-box; margin: 0; padding: 0; }}
        body {{
          background: #0B0F17;
          color: #F8FAFC;
          font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
          overflow: hidden;
        }}
        .hero-shell {{
          display: grid;
          grid-template-columns: 45% 55%;
          align-items: center;
          min-height: 450px;
          background: radial-gradient(circle at 80% 35%, rgba(20, 241, 217, 0.12), transparent 55%), #0B0F17;
          border: 1px solid rgba(148, 163, 184, 0.18);
          border-radius: 18px;
          overflow: hidden;
          padding: 28px 32px;
          gap: 24px;
        }}
        .left-zone {{
          display: flex;
          flex-direction: column;
          justify-content: space-between;
          gap: 18px;
          z-index: 2;
        }}
        .eyebrow {{
          display: inline-flex;
          align-items: center;
          gap: 8px;
          font-size: 11px;
          font-weight: 700;
          letter-spacing: 0.12em;
          text-transform: uppercase;
          color: #14F1D9;
          background: rgba(20, 241, 217, 0.1);
          border: 1px solid rgba(20, 241, 217, 0.3);
          padding: 6px 12px;
          border-radius: 999px;
          width: fit-content;
        }}
        .story-title {{
          font-size: 36px;
          font-weight: 800;
          line-height: 1.08;
          letter-spacing: -0.02em;
          color: #FFFFFF;
          min-height: 80px;
          transition: opacity 0.28s ease;
        }}
        .story-title span {{
          color: #14F1D9;
        }}
        .story-sub {{
          font-size: 14px;
          line-height: 1.55;
          color: #CBD5E1;
          min-height: 46px;
        }}
        .stage-pills {{
          display: flex;
          gap: 8px;
          flex-wrap: wrap;
        }}
        .stage-pill {{
          font-size: 11px;
          font-weight: 600;
          padding: 6px 11px;
          border-radius: 8px;
          border: 1px solid rgba(148, 163, 184, 0.25);
          background: rgba(15, 23, 42, 0.85);
          color: #94A3B8;
          cursor: pointer;
          transition: all 0.2s ease;
        }}
        .stage-pill.active {{
          border-color: #14F1D9;
          color: #0B0F17;
          background: #14F1D9;
        }}
        .cta-row {{
          display: flex;
          align-items: center;
          gap: 12px;
          margin-top: 4px;
        }}
        .cta-btn {{
          background: linear-gradient(135deg, #14F1D9, #3B82F6);
          color: #0B0F17;
          font-weight: 800;
          font-size: 13px;
          padding: 11px 20px;
          border: none;
          border-radius: 10px;
          cursor: pointer;
          box-shadow: 0 8px 24px rgba(20, 241, 217, 0.25);
        }}
        .cta-btn:hover {{ filter: brightness(1.08); }}
        .scrubber-btn {{
          background: rgba(30, 41, 59, 0.9);
          color: #E2E8F0;
          border: 1px solid rgba(148, 163, 184, 0.3);
          font-size: 12px;
          font-weight: 600;
          padding: 10px 14px;
          border-radius: 10px;
          cursor: pointer;
        }}
        .right-zone {{
          position: relative;
          border-radius: 14px;
          overflow: hidden;
          border: 1px solid rgba(20, 241, 217, 0.22);
          background: #05080F;
          height: 390px;
          display: flex;
          align-items: center;
          justify-content: center;
        }}
        canvas#heroCanvas {{
          width: 100%;
          height: 100%;
          object-fit: cover;
          display: block;
        }}
        .frame-hud {{
          position: absolute;
          bottom: 12px;
          left: 12px;
          right: 12px;
          display: flex;
          align-items: center;
          justify-content: space-between;
          background: rgba(11, 15, 23, 0.82);
          backdrop-filter: blur(8px);
          border: 1px solid rgba(148, 163, 184, 0.22);
          border-radius: 10px;
          padding: 8px 12px;
          font-size: 11px;
          color: #CBD5E1;
        }}
        .frame-slider {{
          width: 48%;
          accent-color: #14F1D9;
          cursor: pointer;
        }}
        @media (max-width: 820px) {{
          .hero-shell {{ grid-template-columns: 1fr; padding: 20px; }}
          .right-zone {{ height: 260px; }}
        }}
      </style>
    </head>
    <body>
      <div class="hero-shell">
        <div class="left-zone">
          <div class="eyebrow">REPAIRLOOP AI • HOLOGRAPHIC TRIAGE</div>
          <h1 class="story-title" id="storyTitle">Don't Trash It. <span>Decide Smarter.</span></h1>
          <p class="story-sub" id="storySub">
            Upload a device photo and symptom note to separate visible damage from unconfirmed internal faults—before spending a dollar.
          </p>

          <div class="stage-pills">
            <button class="stage-pill active" data-stage="0">01 · Intake</button>
            <button class="stage-pill" data-stage="1">02 · Vision &amp; Memory</button>
            <button class="stage-pill" data-stage="2">03 · Cost vs. Carbon</button>
          </div>

          <div class="cta-row">
            <button class="cta-btn" id="ctaAnalyze">Analyze Device Now ↓</button>
            <button class="scrubber-btn" id="togglePlay">⏸ Pause Scrub</button>
          </div>
        </div>

        <div class="right-zone" id="frameBox">
          <canvas id="heroCanvas" width="680" height="382"></canvas>
          <div class="frame-hud">
            <span id="frameLabel">FRAME 001 / 192</span>
            <input type="range" min="0" max="23" value="0" class="frame-slider" id="frameSlider" aria-label="Scrub holographic teardown frames" />
            <span>HOLOGRAM STREAM</span>
          </div>
        </div>
      </div>

      <script>
        const frames = {frames_json};
        const stages = [
          {{
            title: "Don't Trash It. <span>Decide Smarter.</span>",
            sub: "Upload a device photo and symptom note to separate visible damage from unconfirmed internal faults—before spending a dollar."
          }},
          {{
            title: "Multi-Agent <span>Vision &amp; Memory.</span>",
            sub: "Five LangGraph specialists + Vectorize Hindsight recall your DIY skill, budget tier, and prior model fault patterns."
          }},
          {{
            title: "Clear Cost vs. <span>Carbon Trade-Offs.</span>",
            sub: "Compare Repair vs. Reuse vs. Recycle with grounded CSV pricing, battery safety gates, and a 1-page Technician Intake PDF."
          }}
        ];

        const canvas = document.getElementById("heroCanvas");
        const ctx = canvas.getContext("2d");
        const slider = document.getElementById("frameSlider");
        const frameLabel = document.getElementById("frameLabel");
        const titleEl = document.getElementById("storyTitle");
        const subEl = document.getElementById("storySub");
        const pills = document.querySelectorAll(".stage-pill");

        const imgs = frames.map((src) => {{
          const im = new Image();
          im.src = src;
          return im;
        }});

        let currentIdx = 0;
        let autoPlay = true;

        function setStage(stageIdx) {{
          pills.forEach((p, idx) => p.classList.toggle("active", idx === stageIdx));
          titleEl.innerHTML = stages[stageIdx].title;
          subEl.textContent = stages[stageIdx].sub;
        }}

        function drawIndex(idx) {{
          if (!imgs.length) return;
          currentIdx = Math.max(0, Math.min(imgs.length - 1, idx));
          const im = imgs[currentIdx];
          if (im.complete && im.naturalWidth > 0) {{
            ctx.drawImage(im, 0, 0, canvas.width, canvas.height);
          }}
          slider.max = String(Math.max(0, imgs.length - 1));
          slider.value = String(currentIdx);
          const approx192 = Math.min(192, Math.round((currentIdx / Math.max(1, imgs.length - 1)) * 191) + 1);
          frameLabel.textContent = "FRAME " + String(approx192).padStart(3, "0") + " / 192";
          const stageIdx = currentIdx < imgs.length * 0.34 ? 0 : (currentIdx < imgs.length * 0.68 ? 1 : 2);
          setStage(stageIdx);
        }}

        if (imgs[0]) {{
          imgs[0].onload = () => drawIndex(0);
        }}

        // Sync with parent Streamlit page scroll when available
        try {{
          window.parent.addEventListener("scroll", () => {{
            const sy = window.parent.scrollY || 0;
            const idx = Math.min(imgs.length - 1, Math.floor((sy / 420) * (imgs.length - 1)));
            if (sy > 5 && imgs.length > 1) {{
              autoPlay = false;
              document.getElementById("togglePlay").textContent = "▶ Play Loop";
              drawIndex(idx);
            }}
          }}, {{ passive: true }});
        }} catch (e) {{}}

        slider.addEventListener("input", (e) => {{
          autoPlay = false;
          document.getElementById("togglePlay").textContent = "▶ Play Loop";
          drawIndex(Number(e.target.value));
        }});

        pills.forEach((pill) => {{
          pill.addEventListener("click", () => {{
            autoPlay = false;
            document.getElementById("togglePlay").textContent = "▶ Play Loop";
            const st = Number(pill.dataset.stage);
            const targetFrame = Math.floor((st / 2.2) * (imgs.length - 1));
            drawIndex(targetFrame);
          }});
        }});

        document.getElementById("togglePlay").addEventListener("click", (e) => {{
          autoPlay = !autoPlay;
          e.target.textContent = autoPlay ? "⏸ Pause Scrub" : "▶ Play Loop";
        }});

        document.getElementById("ctaAnalyze").addEventListener("click", () => {{
          try {{
            const target = window.parent.document.getElementById("rl-sec-analyze");
            if (target) target.scrollIntoView({{ behavior: "smooth", block: "start" }});
          }} catch (e) {{}}
        }});

        setInterval(() => {{
          if (autoPlay && imgs.length > 1) {{
            drawIndex((currentIdx + 1) % imgs.length);
          }}
        }}, 130);
      </script>
    </body>
    </html>
    """
    components.html(html, height=475, scrolling=False)
