# RepairLoop AI — HackwithHyderabad 4.0 Demo Video Script (75 Seconds)

**Target URL:** `http://localhost:5173/` (React + Vite) backed by FastAPI (`http://127.0.0.1:8000`)  
*(Alternative Streamlit UI: `streamlit run frontend/app.py` at `http://localhost:8501`)*  
**Pre-Recording Checklist:**
1. Run `.venv\Scripts\python.exe scripts/seed_demo_data.py` so SQLite + Hindsight Cloud (`priya-returning`) are pre-seeded.
2. Keep `demo_assets/cracked_iphone13.jpg` and `demo_assets/demo_inputs.json` open for fast drag-and-drop / copy-paste.
3. Verify the top-right navbar pill reads **`API LIVE`** and toggle **Device Intake** to **`LIVE FASTAPI (/api/v1/analyze)`**.

---

## Shot-by-Shot Recording & Voiceover Guide

### 0:00 – 0:12 | Shot 1: Cinematic 192-Frame Hero & Problem Hook
- **On-Screen Action:**
  - Start at `0px` on `http://localhost:5173/` (`Give Every Device A Second Life.`, `FRAME 001 / 192`).
  - Scroll smoothly down to ~50% (`FRAME ~096 / 192`, Stage 2 X-ray scan) and then to `FRAME 192 / 192` into `#technology` (**Real-Time Agent Execution Topology**).
- **Voiceover:**
  > "Every year, millions of fixable smartphones and laptops become e-waste because repair costs, part compatibility, and safety risks are scattered. Meet **RepairLoop AI**—a multi-agent circular electronics decision platform."

---

### 0:12 – 0:28 | Shot 2: Profile A (Alex — Interaction 1) vs. Profile B (Priya — Interaction 5+)
- **On-Screen Action:**
  - Click **Analyze Device** in the navbar to jump to `#workspace`.
  - Select **`Profile A: Alex — First-Time User (Interaction 1)`**, drag-and-drop `demo_assets/cracked_iphone13.jpg`, keep `Apple` / `iPhone 13`, paste `"Screen is cracked in the top-right corner; touch sometimes stops responding"`, and click **Run Multi-Agent Assessment** (or show the baseline `Baseline (Interaction 1)` Hindsight strip).
  - Switch `Hindsight Profile ID` to **`Profile B: Priya — Returning User (Interaction 5+)`** and click **Run Multi-Agent Assessment**.
  - Point cursor at the **Hindsight Memory** strip in the Verdict card and the **5 Specialist Agent Cards**.
- **Voiceover:**
  > "For a first-time user like Alex, RepairLoop AI runs a baseline assessment. But for Priya—a returning user powered by **Vectorize Hindsight** memory—our LangGraph orchestrator recalls her past ThinkPad and Pixel repairs, her beginner-friendly DIY preference under $80, and prior iPhone 13 display checks—personalizing the recommendation automatically via GPT OSS 120B."

---

### 0:28 – 0:46 | Shot 3: Trust, Hazard Safety & Cost vs. Carbon Trade-Offs
- **On-Screen Action:**
  - Scroll slightly to **Observed Facts vs. Unconfirmed Possibilities** (`Directly Observed` vs. `Possible / Unconfirmed` + `Required Physical Checks`).
  - Click **ThinkPad T14 Gen 2 (`HAZARD · Pro Only`)** preset briefly to flash the crimson **Important Safety & Uncertainty Warnings** banner (*swollen Li-Ion battery — do not puncture*).
  - Scroll to **Repair vs. Reuse vs. Recycle Trade-Offs** and toggle **`Cost vs. CO₂e`** → **`Mass Recovery (kg)`**.
- **Voiceover:**
  > "Trust comes from transparency: RepairLoop AI separates directly observed photo damage from unconfirmed internal faults, enforces strict lithium-ion thermal safety gates, and compares Repair, Reuse, and Recycling with labeled cost and CO₂e estimates—never inventing unverified prices."

---

### 0:46 – 1:00 | Shot 4: Zero-Fabrication Clarification Loop
- **On-Screen Action:**
  - Click the **Unknown Smartphone (`Missing Model`)** preset card.
  - Show the **`Clarification Required — Zero Fabrication Guard`** modal popping up automatically.
  - Type `Google` / `Pixel 7` and click **Supply Model & Re-Run**.
- **Voiceover:**
  > "When critical details are missing, RepairLoop AI refuses to hallucinate part compatibility—it pauses downstream agents and triggers a Clarification Loop until the exact model is confirmed."

---

### 1:00 – 1:15 | Shot 5: Verified Knowledge Base & 1-Page Technician Intake PDF + QR
- **On-Screen Action:**
  - Click **Technician Intake PDF & QR** on the Verdict card to open the 1-page Intake Sheet modal (showing your RepairLoop AI logo, safety flags, bench checks, and **`Backend PDF`** / **`Backend QR`** buttons).
  - Close modal and click the **Knowledge Base** tab to show verified `parts.csv` and `repair_guides/` records.
- **Voiceover:**
  > "Finally, users can browse verified parts and guides or export a 1-page **Technician Intake Sheet PDF and QR code** for seamless repair-shop handoff. RepairLoop AI—helping every device earn a second life."
