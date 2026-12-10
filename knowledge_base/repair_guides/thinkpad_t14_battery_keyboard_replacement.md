---
guide_id: 2
device_model: "ThinkPad T14 Gen 2"
device_category: "laptop"
issue: "Battery degradation, swollen cell inspection, or keyboard replacement"
procedure_summary: "Disable internal battery in BIOS, remove captive bottom cover screws, disconnect battery connector from motherboard before servicing battery pack or keyboard bezel screws, verify power-on diagnostics."
skill_level: "Intermediate"
safety_cautions:
  - "Battery / thermal hazard: If the battery is swollen, bulging, hot, or emitting odor/smoke, DO NOT attempt DIY removal—isolate the laptop on a non-flammable surface and take it to a qualified technician."
  - "Disconnect AC adapter and disable the internal battery in BIOS before opening the chassis."
  - "ESD protection: Ground yourself before touching motherboard connectors or keyboard ribbon cables."
  - "Use only plastic spudgers near battery pouch cells; never use metal pry tools."
source_url: "https://example.invalid/sample_demo/guides/thinkpad-t14-battery-keyboard"
source: "sample_demo"
date_checked: "2026-12-10"
verification_status: "sample_demo_curated"
---

# [SAMPLE_DEMO] ThinkPad T14 Gen 2 Battery & Keyboard Replacement Guide

> **Notice:** This document is curated **sample/demo** knowledge-base data for RepairLoop AI, not a live OEM Hardware Maintenance Manual.

- **Guide ID:** 2
- **Device Model:** Lenovo ThinkPad T14 Gen 2 (laptop)
- **Issue:** Battery not holding charge, swollen battery triage, or stuck/unresponsive keyboard keys
- **Skill Level:** Intermediate (30–45 minutes for battery; 45–60 minutes for top-loading keyboard)
- **Source URL:** https://example.invalid/sample_demo/guides/thinkpad-t14-battery-keyboard
- **Date Checked:** 2026-12-10

## Procedure Summary
Disable internal battery in BIOS, remove captive bottom cover screws, disconnect battery connector from motherboard before servicing the 50Wh battery pack or keyboard bezel screws, then verify charging and key matrix diagnostics.

## Step-by-Step Overview
1. **Power & BIOS Isolation:** Unplug AC power, enter BIOS Setup (Config -> Power -> Disable Built-in Battery), and wait for the system to shut down.
2. **Bottom Cover Access:** Loosen the captive Phillips screws on the base cover and gently release perimeter clips using a plastic opening tool.
3. **Battery Disconnect:** Immediately unplug the internal battery cable from the system board before touching any other component.
4. **Battery Replacement (Non-Swollen Only):** Unscrew the retaining screws securing the 50Wh internal battery pack, lift straight out, install the verified replacement battery, and torque fasteners evenly.
5. **Keyboard Replacement (If Applicable):** Remove the two keyboard retention screws accessible from the underside, slide the keyboard frame slightly forward from the top side to disengage tabs, unlatch the two underside ribbon ZIF connectors, and install the replacement keyboard.
6. **Post-Repair Check:** Reconnect battery, refit bottom cover, plug in AC adapter to re-enable battery, and verify charge threshold and full key responsiveness.

## Safety Cautions
- **Swollen Battery / Fire Risk:** Never puncture, flex, or press a swollen Li-Ion pouch cell. Do not ship a swollen battery via standard mail; use certified hazardous e-waste or technician handling.
- **Liquid Spill Caveat:** If keyboard failure followed a liquid spill, inspect the motherboard for corrosion before installing a new keyboard.
