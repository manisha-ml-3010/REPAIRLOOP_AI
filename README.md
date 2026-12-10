# RepairLoop AI

**AI-Powered Circular Electronics Decision-Support Platform (Repair, Reuse, or Recycle)**

RepairLoop AI turns a user's device photograph and symptom description into an explainable, evidence-aware assessment for damaged smartphones and laptops—helping consumers, technicians, and sustainability initiatives compare **repair**, **reuse**, and **recycling** options.

> [!IMPORTANT]
> **Scope & Safety Note:** RepairLoop AI is a **decision-support tool**, not a certified repair diagnosis system. A photograph cannot reliably reveal every internal or electrical fault. All cost ranges, part availability statuses, and environmental impact figures are **labeled estimates** unless backed by verified current data. Do not attempt hazardous repairs (such as opening swollen or punctured batteries)—always defer to qualified technicians.

---

## Multi-Agent Architecture (LangGraph)

RepairLoop AI uses a **Master Orchestrator** coordinating **5 specialist agents** over a shared Pydantic `AgentOutputContract` schema, backed by a local verified knowledge base (`devices.csv`, `parts.csv`, `repair_guides/`):

```text
User Input (Image + Symptoms + Category/Model)
   │
   ▼
Master Orchestrator (LangGraph)
   │
   ▼
1. Diagnosis Agent          ──► Visible observations, possible faults, uncertainty & required checks
   │
   ├──► 2. Repairability Agent   (parallel) ──► Feasibility, complexity, part needs, cost estimate
   ├──► 3. Resource Agent        (parallel) ──► Verified repair guides, compatible parts, recycling options
   └──► 4. Sustainability Agent  (parallel) ──► Repair vs. reuse vs. recycle impact with explicit assumptions
   │
   ▼
5. Decision Agent           ──► Ranked recommendation, rationale, caveats, & next steps
   │
   ▼
Evidence & Consistency Validation ──► Final Report + 1-Page Technician Intake Sheet (PDF & QR)
```

---

## Repository Structure & Team Ownership

```text
RepairLoop-AI/
├── agents/                 # Master Orchestrator & 5 specialist agents
│   ├── orchestrator.py     # Kushal — LangGraph workflow, retries, validation
│   ├── diagnosis_agent.py  # Manisha — Image & symptom analysis
│   ├── repairability_agent.py
│   ├── resource_agent.py
│   ├── sustainability_agent.py
│   └── decision_agent.py
├── backend/                # Akila — FastAPI routes, SQLite models, Pydantic schemas
├── frontend/               # Aisha — Streamlit UI, Cost vs. Carbon chart, hazard badges, uncertainty dialog
├── knowledge_base/         # Manasa — Verified devices.csv, parts.csv, repair_guides/
├── services/               # Manasa — Image, retrieval, cost, & sustainability services
├── reports/                # Kushal — Generated 1-page Technician Intake Sheet PDFs & QR exports
├── tests/                  # Kushal — Unit, API, and end-to-end workflow tests
├── .env.example
├── .gitignore
├── README.md
└── requirements.txt
```

### Team Assignments
1. **Kushal (Team Leader):** `agents/orchestrator.py`, `reports/`, `tests/`, `README.md`, `requirements.txt`
2. **Aisha (Frontend):** `frontend/` (Streamlit app, Cost vs. Carbon chart, hazard badges, uncertainty dialog)
3. **Akila (Backend & DB):** `backend/` (FastAPI routes, SQLite models, Pydantic schemas)
4. **Manisha (Specialist Agents):** `agents/` (Diagnosis, Repairability, Resource, Sustainability, Decision)
5. **Manasa (Data & Services):** `services/`, `knowledge_base/`

---

## Quickstart (Local Setup)

### 1. Create & Activate Virtual Environment
```bash
python -m venv .venv
# Windows (PowerShell)
.venv\Scripts\Activate.ps1
# macOS / Linux
source .venv/bin/activate
```

### 2. Install Dependencies
```bash
pip install -r requirements.txt
```

### 3. Configure Environment Variables
```bash
cp .env.example .env
# Edit .env and add your GEMINI_API_KEY / LLM_API_KEY
```

### 4. Run the FastAPI Backend
```bash
uvicorn backend.main:app --reload
```

### 5. Run the Streamlit Frontend
In a separate terminal (with `.venv` activated):
```bash
streamlit run frontend/app.py
```

### 6. Run Tests
```bash
pytest
```

---

## Hackathon Demo Flow

1. **Standard Damaged Smartphone / Laptop Scenario:**
   - Upload a photo of a damaged device (e.g., cracked smartphone screen) and enter symptoms (*"The screen is cracked; touch sometimes does not respond."*).
   - Review **visible observations vs. unconfirmed internal faults** flagged by the Diagnosis Agent.
   - Inspect the **Cost vs. Carbon trade-off chart**, **hazard badges**, and verified **parts/repair guide sources**.
   - Export the **1-page Technician Intake Sheet (PDF + QR code)** for handoff or record-keeping.
2. **Edge-Case Scenario (Missing Model Info):**
   - Submit a device photo without specifying the brand/model.
   - Observe the orchestrator's **clarification / uncertainty loop** prompting for missing details or marking the assessment as uncertain rather than fabricating compatibility or pricing.
