"""Realistic, domain-accurate mock datasets and fallback report generator for RepairLoop AI."""

from __future__ import annotations

from datetime import datetime, timezone
import uuid
from typing import Any

DATE_CHECKED = "2026-12-10"

SAMPLE_SCENARIOS: dict[str, dict[str, Any]] = {
    "Smartphone — Lifting Back Glass (Thermal Hazard Demo)": {
        "category": "Smartphones",
        "brand_model": "Apple iPhone 13",
        "symptoms": "Back glass is separating on the left edge, phone gets hot while charging, and battery percentage jumps from 45% to 8%.",
        "scenario_key": "swollen_battery",
    },
    "Laptop — Cracked Display & Hinge Strain": {
        "category": "Laptops",
        "brand_model": "Dell XPS 13 9310",
        "symptoms": "Spiderweb crack on lower-right screen corner with flickering horizontal lines; hinge feels stiff when opening.",
        "scenario_key": "cracked_laptop_display",
    },
    "Smartphone — Missing Model & USB-C Charging Failure (Triggers Clarification)": {
        "category": "Smartphones",
        "brand_model": "",
        "symptoms": "USB-C cable feels loose and device will not fast-charge or connect to laptop over data.",
        "scenario_key": "usb_c_no_charge",
    },
    "Laptop — Clean Exterior vs. Liquid Spill (Triggers Conflict Check)": {
        "category": "Laptops",
        "brand_model": "Lenovo ThinkPad T14 Gen 3",
        "symptoms": "Coffee spilled near keyboard yesterday; laptop shut off unexpectedly this morning even though exterior looks clean.",
        "scenario_key": "laptop_liquid_conflict",
    },
}

MOCK_PARTS: list[dict[str, Any]] = [
    {
        "part_id": "PRT-IP13-BAT",
        "name": "iPhone 13 Replacement Li-Ion Battery (3227 mAh + Adhesive Strips)",
        "category": "Smartphones",
        "compatible_models": ["Apple iPhone 13", "iPhone 13 (A2633)"],
        "compatibility_status": "verified",
        "availability": "In Stock (Ships in 24h)",
        "supplier": "iFixit Parts Store",
        "cost_min_usd": 39.0,
        "cost_max_usd": 55.0,
        "source": "iFixit OEM/Tier-1 Catalog",
        "date_checked": DATE_CHECKED,
        "hazard_note": "High-energy Li-Ion cell; never pry or puncture swollen cells.",
        "url": "https://www.ifixit.com/Parts/iPhone_13",
    },
    {
        "part_id": "PRT-XPS13-LCD",
        "name": "Dell XPS 13 9310 13.4\" FHD+ Complete Display Assembly",
        "category": "Laptops",
        "compatible_models": ["Dell XPS 13 9310"],
        "compatibility_status": "verified",
        "availability": "In Stock (2–3 business days)",
        "supplier": "Dell Parts Direct / Parts-People",
        "cost_min_usd": 175.0,
        "cost_max_usd": 245.0,
        "source": "Dell Service Parts Index",
        "date_checked": DATE_CHECKED,
        "hazard_note": "Disconnect main battery cable and discharge residual power before unseating eDP connector.",
        "url": "https://www.dell.com/support",
    },
    {
        "part_id": "PRT-XPS13-HNG",
        "name": "XPS 13 9310 Left/Right Display Hinge Clutch Pair",
        "category": "Laptops",
        "compatible_models": ["Dell XPS 13 9310", "Dell XPS 13 9305"],
        "compatibility_status": "likely",
        "availability": "Limited Stock (4 units)",
        "supplier": "NotebookParts Hub",
        "cost_min_usd": 24.0,
        "cost_max_usd": 38.0,
        "source": "Secondary Refurbisher Ledger",
        "date_checked": DATE_CHECKED,
        "hazard_note": "Verify exact 9310 vs. 9305 screw boss spacing before assembly.",
        "url": "https://www.ifixit.com",
    },
    {
        "part_id": "PRT-USBC-MOD",
        "name": "Universal USB-C Daughterboard / Charging Port Sub-PCB",
        "category": "Smartphones",
        "compatible_models": ["Multiple Android USB-C Models"],
        "compatibility_status": "unknown",
        "availability": "Verify Model SKU Required",
        "supplier": "MobileSentrix Marketplace",
        "cost_min_usd": 14.0,
        "cost_max_usd": 29.0,
        "source": "Aftermarket Distributor Feed",
        "date_checked": DATE_CHECKED,
        "hazard_note": "Pinout and flex cable geometry vary strictly by exact model revision.",
        "url": "https://www.ifixit.com",
    },
    {
        "part_id": "PRT-GEN-90W-AC",
        "name": "Generic 45W Barrel-Tip Laptop Charger (Non-PD)",
        "category": "Laptops",
        "compatible_models": ["Legacy Barrel-Port Laptops"],
        "compatibility_status": "incompatible",
        "availability": "In Stock",
        "supplier": "Third-Party Retail",
        "cost_min_usd": 18.0,
        "cost_max_usd": 25.0,
        "source": "Retail Spec Cross-Check",
        "date_checked": DATE_CHECKED,
        "hazard_note": "Incompatible with USB-C PD laptops (XPS 13 9310 / ThinkPad T14 Gen 3).",
        "url": "https://www.usb.org",
    },
    {
        "part_id": "PRT-T14-KB",
        "name": "Lenovo ThinkPad T14 Gen 3 Spill-Resistant Backlit Keyboard",
        "category": "Laptops",
        "compatible_models": ["Lenovo ThinkPad T14 Gen 3"],
        "compatibility_status": "verified",
        "availability": "In Stock",
        "supplier": "Lenovo Encompass Parts",
        "cost_min_usd": 65.0,
        "cost_max_usd": 92.0,
        "source": "Lenovo Authorized Parts Lookup",
        "date_checked": DATE_CHECKED,
        "hazard_note": "Liquid damage may also affect mainboard EC/power rails; inspect motherboard before powering.",
        "url": "https://pcsupport.lenovo.com",
    },
]

MOCK_GUIDES: list[dict[str, Any]] = [
    {
        "guide_id": "GD-IP13-BAT",
        "title": "iPhone 13 Battery Safety Inspection & Replacement Protocol",
        "category": "Smartphones",
        "device_model": "Apple iPhone 13",
        "skill_level": "Certified Technician Only",
        "estimated_time": "45–60 min (ESD bench)",
        "tools_required": [
            "ESD wrist strap & fire-safe Li-Ion containment tray",
            "Pentalobe P2 & Tri-point Y000 drivers",
            "Isopropyl alcohol (99%) — never heat swollen batteries",
            "Non-conductive nylon spudger",
        ],
        "safety_critical": True,
        "source": "iFixit + Apple Self Service Repair Manual",
        "date_checked": DATE_CHECKED,
        "steps": [
            {
                "step_no": 1,
                "title": "Pre-Triage Thermal & Swelling Gate",
                "instruction": "Do NOT power on, charge, or apply heat if the rear glass or screen is lifting. Place device in a non-flammable containment area.",
                "caution": "CRITICAL: Never pry, bend, or puncture a swollen lithium-ion cell.",
            },
            {
                "step_no": 2,
                "title": "Discharge Verification (Technician Only)",
                "instruction": "Certified technicians discharge below 25% via controlled resistive load before opening adhesive seals.",
                "caution": "Charged swollen cells carry thermal runaway risk.",
            },
            {
                "step_no": 3,
                "title": "Disconnect Battery & Display Flex Cables",
                "instruction": "Remove lower pentalobe screws, open display slowly with suction, and disconnect battery connector first.",
                "caution": "Avoid metal tools near battery terminals.",
            },
            {
                "step_no": 4,
                "title": "Stretch-Release Adhesive Removal & Seal",
                "instruction": "Pull stretch-release tabs at low angle; install verified OEM/Tier-1 replacement battery and water-resistance gasket.",
                "caution": "Recycle spent battery at a certified e-waste / Call2Recycle drop-off.",
            },
        ],
    },
    {
        "guide_id": "GD-XPS13-LCD",
        "title": "Dell XPS 13 9310 Display Assembly & Hinge Replacement",
        "category": "Laptops",
        "device_model": "Dell XPS 13 9310",
        "skill_level": "Intermediate DIY",
        "estimated_time": "50–75 min",
        "tools_required": [
            "Torx T5 screwdriver",
            "Phillips #00 precision driver",
            "Plastic opening picks & ESD mat",
        ],
        "safety_critical": False,
        "source": "Dell XPS 13 9310 Service Manual",
        "date_checked": DATE_CHECKED,
        "steps": [
            {
                "step_no": 1,
                "title": "Power Down & Remove Bottom Cover",
                "instruction": "Shut down completely, unplug USB-C power, and remove the 8 Torx T5 screws on the base cover.",
                "caution": "Keep screws mapped by length to avoid chassis dimpling.",
            },
            {
                "step_no": 2,
                "title": "Isolate Battery & Drain Residual Power",
                "instruction": "Unplug the battery cable from the system board and hold the power button for 10 seconds.",
                "caution": "Skipping battery isolation risks blowing the display backlight fuse.",
            },
            {
                "step_no": 3,
                "title": "Release Antenna & eDP Bracket",
                "instruction": "Unscrew the metal display cable bracket, lift the eDP latch straight up, and gently unroute WLAN leads.",
                "caution": "Do not tug coaxial antenna connectors by the wire.",
            },
            {
                "step_no": 4,
                "title": "Swap Display Assembly & Calibrate Hinges",
                "instruction": "Remove hinge screws while supporting the lid, mount the replacement panel, and verify smooth lid torque.",
                "caution": "Inspect hinge brass standoffs for stripped threads before final torque.",
            },
        ],
    },
    {
        "guide_id": "GD-USBC-CLEAN",
        "title": "Non-Invasive USB-C Port Debris Inspection & Safe Cleaning",
        "category": "Smartphones",
        "device_model": "General USB-C Smartphones",
        "skill_level": "Beginner Friendly",
        "estimated_time": "10–15 min",
        "tools_required": [
            "Flashlight / magnifying loupe",
            "Wooden or plastic ESD-safe dental pick (NO metal pins)",
            "Bulb air blower (avoid high-pressure canned propellant)",
        ],
        "safety_critical": False,
        "source": "RepairLoop Circular Maintenance Standard",
        "date_checked": DATE_CHECKED,
        "steps": [
            {
                "step_no": 1,
                "title": "Power Off Device Completely",
                "instruction": "Shut down the phone before inserting any non-conductive pick into the USB-C receptacle.",
                "caution": "Never use metal needles or paperclips — they short VBUS pins and bend the central tongue.",
            },
            {
                "step_no": 2,
                "title": "Inspect & Sweep Compacted Lint",
                "instruction": "Under bright light, gently sweep around the outer wall of the central connector tongue with a plastic pick.",
                "caution": "Do not apply lateral force to the fragile center PCB tongue.",
            },
            {
                "step_no": 3,
                "title": "Known-Good Cable & Adapter Cross-Check",
                "instruction": "Test with a certified USB-IF cable and clean 20W+ PD adapter before ordering a daughterboard.",
                "caution": "If pins appear green/corroded or scorched, stop and seek technician diagnosis.",
            },
        ],
    },
]

SEEDED_HISTORY: list[dict[str, Any]] = [
    {
        "analysis_id": "RL-2026-8419",
        "created_at": "2026-12-09 16:42 UTC",
        "category": "Laptops",
        "brand_model": "Dell XPS 13 9310",
        "symptoms": "Cracked lower-right screen bezel and flickering lines after backpack drop.",
        "recommended_action": "Repair",
        "skill_level": "Intermediate DIY",
        "hazard_alerts": [{"title": "Sharp Glass & Backlight Voltage Caution", "severity": "caution"}],
        "estimated_cost_range": "$175 – $245 USD",
        "co2_saved_kg": 182.0,
        "confidence": "Medium-High",
    },
    {
        "analysis_id": "RL-2026-8392",
        "created_at": "2026-12-08 11:15 UTC",
        "category": "Smartphones",
        "brand_model": "Apple iPhone 13",
        "symptoms": "Back glass lifting along volume side; sudden battery drops and excessive warmth.",
        "recommended_action": "Repair (Certified Tech)",
        "skill_level": "Certified Technician Only",
        "hazard_alerts": [{"title": "Thermal Battery Hazard", "severity": "critical"}],
        "estimated_cost_range": "$69 – $99 USD",
        "co2_saved_kg": 54.0,
        "confidence": "High (Visual Cues)",
    },
    {
        "analysis_id": "RL-2026-8304",
        "created_at": "2026-12-06 09:05 UTC",
        "category": "Laptops",
        "brand_model": "HP Pavilion 15 (2018)",
        "symptoms": "Severe motherboard corrosion after water spill; broken chassis mounts and dead GPU.",
        "recommended_action": "Recycle",
        "skill_level": "Certified Technician Only",
        "hazard_alerts": [{"title": "Liquid / Corrosion Short Risk", "severity": "critical"}],
        "estimated_cost_range": "$290 – $420 USD",
        "co2_saved_kg": 41.0,
        "confidence": "Medium",
    },
]


def build_mock_report(
    category: str,
    brand_model: str,
    symptoms: str,
    image_meta: dict[str, Any] | None = None,
    clarifications: dict[str, str] | None = None,
) -> dict[str, Any]:
    """Generate a rich, structured assessment report matching the FastAPI Pydantic schema."""
    text_blob = f"{brand_model} {symptoms}".lower()
    clarifications = clarifications or {}
    model_display = brand_model.strip() if brand_model and brand_model.strip() else "Unverified Model (Clarification Needed)"
    if clarifications.get("confirmed_model"):
        model_display = clarifications["confirmed_model"].strip()

    is_swollen = any(k in text_blob for k in ["swell", "bulg", "lifting", "puff", "hot", "odor", "smoke"]) or clarifications.get("battery_swollen") == "Yes"
    is_liquid = any(k in text_blob for k in ["spill", "liquid", "water", "coffee", "wet", "corrosion"]) or clarifications.get("liquid_exposure") == "Yes"
    is_screen = any(k in text_blob for k in ["crack", "screen", "display", "hinge", "flicker", "lcd"])
    is_usbc = any(k in text_blob for k in ["usb", "port", "charg", "loose", "cable"])

    analysis_id = f"RL-2026-{uuid.uuid4().hex[:4].upper()}"
    timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

    needs_clarification = False
    clarification_reasons: list[str] = []
    if not brand_model or not brand_model.strip():
        needs_clarification = True
        clarification_reasons.append("Exact brand/model identifier is missing — required to verify part compatibility.")
    if is_liquid and not is_screen and not is_swollen:
        needs_clarification = True
        clarification_reasons.append("Symptom describes internal liquid exposure while exterior photo cues may appear intact.")
    if clarifications:
        needs_clarification = False

    # Base lifecycle assumptions by category
    if category == "Laptops":
        embodied_co2 = 245.0
        repair_co2_saved = 182.0
        reuse_co2_saved = 158.0
        recycle_co2_saved = 42.0
        repair_ewaste_g = 1550
        reuse_ewaste_g = 1480
        recycle_ewaste_g = 680
    else:
        embodied_co2 = 72.0
        repair_co2_saved = 54.0
        reuse_co2_saved = 46.0
        recycle_co2_saved = 14.0
        repair_ewaste_g = 185
        reuse_ewaste_g = 175
        recycle_ewaste_g = 78

    if is_swollen:
        skill_level = "Certified Technician Only"
        estimated_time = "30–60 min (Certified ESD / Thermal Bench)"
        cost_min, cost_max = (69.0, 99.0) if category == "Smartphones" else (95.0, 145.0)
        cost_source = "iFixit / Apple & OEM Battery Service Benchmark"
        recommended_action = "Repair (Certified Technician Only)"
        visible_obs = [
            "Asymmetric chassis / rear cover separation visible along perimeter seam.",
            "Slight upward pressure deformation near the battery compartment zone.",
            "No external burn marks visible on outer enclosure from the submitted angle.",
        ]
        unconfirmed_faults = [
            {
                "category": "Lithium-Ion Cell Gas Off-Gassing / Swelling",
                "confidence": "High (Visual + Symptom Alignment)",
                "uncertainty_note": "Exact internal cell puncture risk and BMS (Battery Management System) damage cannot be verified without bench teardown.",
            },
            {
                "category": "Secondary PMIC / Charging IC Stress",
                "confidence": "Medium",
                "uncertainty_note": "Rapid percentage drops may reflect degraded cell impedance or board-level fuel-gauge fault; photos cannot confirm electrical shorts.",
            },
        ]
        checks = [
            "Power off device immediately and unplug any charger — do NOT apply heat or compression.",
            "Visually inspect from side profile on a flat surface for rocking or seam widening (without pressing on the casing).",
            "Bring device inside a fire-safe container to a certified repair technician or battery stewardship center.",
        ]
        hazards = [
            {
                "title": "Thermal Battery Hazard",
                "severity": "critical",
                "summary": "Signs consistent with a swollen or thermally unstable lithium-ion battery.",
                "prohibition": "NEVER open, pry, heat, crush, or puncture a swollen battery. Risk of thermal runaway, toxic fumes, and fire.",
                "action": "Route immediately to a qualified technician with Li-Ion containment equipment.",
            }
        ]
        next_steps = [
            "Stop charging and keep device away from flammable materials at room temperature.",
            "Export the 1-page Technician Intake PDF/QR below and hand off to a certified repair shop.",
            "Confirm replacement battery carries UL/IEC safety certification and proper adhesive sealing.",
        ]
        parts = [p for p in MOCK_PARTS if "BAT" in p["part_id"] or p["compatibility_status"] in ("unknown", "incompatible")][:3]
        repair_option_title = "Certified Battery Module Replacement & Thermal Safety Check"
        reuse_cost = 195.0 if category == "Smartphones" else 420.0
        recycle_cost = 0.0

    elif is_liquid:
        skill_level = "Certified Technician Only"
        estimated_time = "60–120 min (Ultrasonic & Board Inspection)"
        cost_min, cost_max = (140.0, 290.0)
        cost_source = "Independent Micro-Soldering & OEM Keyboard Benchmark"
        recommended_action = "Repair (Technician Inspection First)"
        visible_obs = [
            "Exterior chassis and keycaps appear visually intact from the uploaded photo.",
            "No obvious external scorch marks or structural warping detected on visible surfaces.",
        ]
        unconfirmed_faults = [
            {
                "category": "Internal PCB Corrosion / Shorted Power Rail",
                "confidence": "Medium-High (Symptom Driven)",
                "uncertainty_note": "Liquid residue under BGA chips, keyboard membrane, and EC controller is invisible in external photos.",
            },
            {
                "category": "Keyboard Membrane / Embedded Controller Fault",
                "confidence": "Medium",
                "uncertainty_note": "Requires internal visual magnification and multimeter rail impedance testing.",
            },
        ]
        checks = [
            "Do NOT power on or plug in the charger — energizing wet rails accelerates galvanic corrosion.",
            "Disconnect external peripherals and keep device stationary (avoid rice or hairdryers).",
            "Have a qualified technician perform internal board inspection and ultrasonic cleaning before quoting parts.",
        ]
        hazards = [
            {
                "title": "Liquid / Corrosion Short Risk",
                "severity": "critical",
                "summary": "Reported liquid spill creates high risk of hidden motherboard shorts and battery-rail arcing.",
                "prohibition": "Do not attempt to power-cycle, jump-start, or disassemble with metallic tools while internal moisture may remain.",
                "action": "Schedule prompt ultrasonic board cleaning with a qualified repair technician.",
            }
        ]
        next_steps = [
            "Keep device powered off and uncharged until inspected internally.",
            "Back up SSD/storage externally (via technician) before board-level remediation.",
            "Compare repair quote against refurbished replacement if motherboard corrosion is extensive.",
        ]
        parts = [p for p in MOCK_PARTS if p["category"] == category][:3]
        repair_option_title = "Board-Level Ultrasonic Cleaning & Keyboard Assembly Replacement"
        reuse_cost = 460.0
        recycle_cost = 0.0

    elif is_screen:
        skill_level = "Intermediate DIY"
        estimated_time = "50–75 min"
        cost_min, cost_max = (175.0, 245.0) if category == "Laptops" else (85.0, 145.0)
        cost_source = "Dell Service Parts & iFixit Display Index"
        recommended_action = "Repair"
        visible_obs = [
            "Localized fracture lines visible near lower display quadrant.",
            "Distortion/flicker pattern suggests damaged LCD/OLED substrate or stressed flex cable.",
            "Bezel alignment near hinge area shows mild mechanical stress.",
        ]
        unconfirmed_faults = [
            {
                "category": "eDP / Display Flex Cable or Hinge Standoff Damage",
                "confidence": "Medium",
                "uncertainty_note": "Cracked brass hinge mounts and micro-torn flex cables cannot be confirmed until bottom cover is opened.",
            },
            {
                "category": "Motherboard Backlight Fuse / GPU Output Fault",
                "confidence": "Low",
                "uncertainty_note": "External monitor test needed to rule out graphics output or backlight rail failure.",
            },
        ]
        checks = [
            "Connect an external HDMI/USB-C monitor to confirm mainboard GPU and OS boot cleanly.",
            "Inspect hinge area gently without forcing lid movement if resistance is felt.",
            "Verify exact panel resolution/connector pin count via serial/service tag before ordering.",
        ]
        hazards = [
            {
                "title": "Sharp Glass & Backlight Voltage Caution",
                "severity": "caution",
                "summary": "Fractured display glass can shed splinters; live eDP lines can blow motherboard backlight fuses.",
                "prohibition": "Never disconnect or reconnect a display cable without first isolating the internal battery.",
                "action": "Wear eye protection, tape cracked glass before handling, and isolate battery first.",
            }
        ]
        next_steps = [
            "Run the external monitor check to confirm healthy mainboard graphics.",
            "Order verified display assembly (and check hinge clutch condition during teardown).",
            "Follow the step-by-step teardown guide in the Knowledge Base.",
        ]
        parts = [p for p in MOCK_PARTS if p["category"] == category][:3]
        repair_option_title = "Complete Display Assembly Replacement & Hinge Inspection"
        reuse_cost = 430.0 if category == "Laptops" else 210.0
        recycle_cost = 0.0

    else:
        skill_level = "Beginner Friendly" if is_usbc else "Intermediate DIY"
        estimated_time = "15–45 min"
        cost_min, cost_max = (0.0, 29.0) if is_usbc else (45.0, 95.0)
        cost_source = "RepairLoop Triage & Aftermarket Sub-PCB Feed"
        recommended_action = "Repair"
        visible_obs = [
            "Outer enclosure appears structurally sound in the submitted image.",
            "Port opening requires close-up macro lighting to distinguish compacted lint from bent pins.",
        ]
        unconfirmed_faults = [
            {
                "category": "Compacted Port Debris vs. Worn USB-C Receptacle",
                "confidence": "Medium",
                "uncertainty_note": "Photos at normal distance cannot verify internal pin oxidation or solder-joint hairline cracks.",
            },
            {
                "category": "Charging IC / Tristar-Hydra Controller Fault",
                "confidence": "Low",
                "uncertainty_note": "Requires USB power meter current-draw check and known-good cable test.",
            },
        ]
        checks = [
            "Test with a known-good certified USB-C cable and wall adapter.",
            "Power off device and inspect port cavity with a flashlight for lint buildup (clean only with a non-conductive plastic pick).",
            "Confirm exact device model number in Settings or on rear/SIM-tray markings before purchasing any sub-board.",
        ]
        hazards = [
            {
                "title": "ESD & Port Short-Circuit Caution",
                "severity": "caution",
                "summary": "Probing powered ports with metallic objects can short VBUS pins and damage the charging IC.",
                "prohibition": "Never use metal pins, needles, or compressed liquid duster inside live ports.",
                "action": "Power off completely and use wooden/plastic ESD-safe tools only.",
            }
        ]
        next_steps = [
            "Perform the 10-minute non-invasive port inspection and known-good cable test.",
            "Confirm exact model SKU to upgrade part compatibility from 'unknown' to 'verified'.",
            "If charging still fails, replace modular USB-C sub-board or consult a local shop.",
        ]
        parts = [p for p in MOCK_PARTS if p["category"] == category or p["compatibility_status"] == "unknown"][:3]
        repair_option_title = "Non-Invasive Port Cleaning / Modular Charging Sub-PCB Replacement"
        reuse_cost = 195.0 if category == "Smartphones" else 380.0
        recycle_cost = 0.0

    repair_mid = round((cost_min + cost_max) / 2.0, 2)
    comparison = [
        {
            "pathway": "Repair",
            "estimated_cost_usd": repair_mid,
            "cost_range_label": f"${cost_min:.0f}–${cost_max:.0f}",
            "co2_saved_kg": repair_co2_saved,
            "ewaste_diverted_g": repair_ewaste_g,
            "lifespan_extension_years": 2.5 if not is_liquid else 1.8,
            "summary": "Restores primary device function, preserves embodied carbon, and avoids new manufacturing.",
        },
        {
            "pathway": "Reuse",
            "estimated_cost_usd": reuse_cost,
            "cost_range_label": f"${reuse_cost * 0.85:.0f}–${reuse_cost * 1.15:.0f} (Net after trade-in/repurpose)",
            "co2_saved_kg": reuse_co2_saved,
            "ewaste_diverted_g": reuse_ewaste_g,
            "lifespan_extension_years": 2.0,
            "summary": "Repurpose current unit as secondary/parts donor and source a certified refurbished replacement.",
        },
        {
            "pathway": "Recycle",
            "estimated_cost_usd": recycle_cost,
            "cost_range_label": "$0 (Certified Take-Back) + New Replacement Cost",
            "co2_saved_kg": recycle_co2_saved,
            "ewaste_diverted_g": recycle_ewaste_g,
            "lifespan_extension_years": 0.0,
            "summary": "Recovers critical minerals (Co, Li, Cu, Au) safely; loses most embodied manufacturing energy.",
        },
    ]

    return {
        "analysis_id": analysis_id,
        "created_at": timestamp,
        "status": "completed",
        "category": category,
        "brand_model": model_display,
        "symptoms": symptoms.strip(),
        "image_meta": image_meta or {},
        "needs_clarification": needs_clarification,
        "clarification_reasons": clarification_reasons,
        "clarifications_applied": clarifications,
        "recommended_action": recommended_action,
        "visible_observations": visible_obs,
        "unconfirmed_faults": unconfirmed_faults,
        "recommended_checks": checks,
        "repair_option": {
            "title": repair_option_title,
            "skill_level": skill_level,
            "estimated_time": estimated_time,
            "required_parts": [p["name"] for p in parts if p["compatibility_status"] != "incompatible"],
            "cost_min_usd": cost_min,
            "cost_max_usd": cost_max,
            "cost_label": f"${cost_min:.0f} – ${cost_max:.0f} USD (Estimate)",
            "cost_source": cost_source,
            "date_checked": DATE_CHECKED,
        },
        "resource_matches": parts,
        "hazard_alerts": hazards,
        "comparison": comparison,
        "methodology": {
            "embodied_co2_kg": embodied_co2,
            "assumptions": [
                f"Baseline embodied manufacturing emissions: {embodied_co2:.0f} kg CO₂e ({category}, cradle-to-gate LCA average).",
                "Repair assumes +2.0 to +2.5 years lifespan extension displacing 75% of a new unit's embodied footprint.",
                "Reuse assumes certified refurbished acquisition with secondary repurposing of intact components.",
                "Recycle reflects certified R2/e-Stewards material recovery (~35–45% mass-equivalent emissions offset) excluding new device purchase.",
                f"Part pricing ranges are non-binding estimates checked on {DATE_CHECKED}; regional labor taxes excluded.",
            ],
            "units": {
                "cost": "USD ($)",
                "carbon": "kg CO₂e avoided vs. buying new",
                "ewaste": "grams (g) of hardware diverted from landfill",
            },
        },
        "next_steps": next_steps,
        "citations": [
            {
                "title": "EU Right to Repair & Repairability Scoring Framework",
                "ref": "European Commission JRC Circular Electronics Methodology",
                "url": "https://ec.europa.eu",
            },
            {
                "title": "EPA Electronics Lifecycle & E-Waste Recovery Factors",
                "ref": "US EPA WARM / Sustainable Materials Management",
                "url": "https://www.epa.gov/smm-electronics",
            },
            {
                "title": "Lithium-Ion Battery Safe Handling & Thermal Runaway Prevention",
                "ref": "Call2Recycle & UL 2580 / IEC 62133 Guidelines",
                "url": "https://www.call2recycle.org",
            },
            {
                "title": f"{category} Service Teardown & Parts Reference",
                "ref": f"iFixit & Manufacturer Service Manuals (Checked {DATE_CHECKED})",
                "url": "https://www.ifixit.com",
            },
        ],
    }
