# RepairLoop AI — Specialist Agents Demo Cheatsheet

## 1. Local Commands
- **Run full orchestrator smoke test:**
  ```powershell
  d:\re\.venv\Scripts\python.exe -m agents.orchestrator
  ```
- **Run 20-scenario evaluation + 2 live demo dry-runs:**
  ```powershell
  d:\re\.venv\Scripts\python.exe -m agents.eval_20_scenarios
  ```

## 2. Live Demo Sample Inputs
- **Demo 1 (Happy Path — Cracked Smartphone Screen):**
  ```json
  {
    "device_category": "Smartphone",
    "brand": "Apple",
    "model": "iPhone 13",
    "symptom_text": "The screen is cracked and touch sometimes does not respond.",
    "image_path": "sample_cracked_phone.jpg"
  }
  ```
- **Demo 2 (Edge Case — Missing Model & Symptom Clarification):**
  ```json
  {
    "device_category": "Laptop",
    "brand": "",
    "model": "",
    "symptom_text": ""
  }
  ```

## 3. Key Talking Points for Judges
- **Zero-Hallucination Grounding:** Agents never invent part prices, SKU compatibility, or CO2e metrics; missing `services/` or `knowledge_base/` data cleanly returns `INCOMPLETE` or `CLARIFICATION_REQUIRED`.
- **Safety-First Triage:** Swollen/thermal battery or liquid hazards immediately trigger technician-referral warnings and block DIY repair recommendations.
- **Explicit Uncertainty:** `DiagnosisAgent` always separates visible observations from unconfirmed internal/motherboard faults.
- **Parallel LangGraph Execution:** `DiagnosisAgent` fans out in parallel to `RepairabilityAgent`, `ResourceAgent`, and `SustainabilityAgent`, then joins into `DecisionAgent` with per-node retry/timeout protection.
