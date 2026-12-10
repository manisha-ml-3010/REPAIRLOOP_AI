---
doc_id: "DOC-001"
title: "E-Waste Mass and Embodied Carbon Benchmark Methodology"
source: "sample_demo"
date_checked: "2026-12-10"
---

# [SAMPLE_DEMO] E-Waste Mass & Embodied Carbon Factors

> **Important:** These benchmarks are curated **sample/demo** reference parameters for RepairLoop AI's deterministic lifecycle engine. All outputs derived from them must be explicitly labeled as **estimates** with units and assumptions.

## 1. Embodied Carbon Factors (`kg CO2e`)
Most of the climate footprint of personal electronics occurs during raw-material extraction, semiconductor fabrication, and final assembly (cradle-to-gate), before the user ever powers on the device.

| Device Category | Typical Mass (`kg`) | Embodied Manufacturing Carbon (`kg CO2e`) | Repair Part & Process Overhead (`kg CO2e`) | Net Repair Carbon Avoided (`kg CO2e`) |
| --- | --- | --- | --- | --- |
| Smartphone | 0.180 (range 0.164–0.197) | 60.0 (range 50–75) | 8.0 | ~52.0 |
| Laptop | 1.450 (range 1.270–1.700) | 240.0 (range 180–320) | 22.0 | ~218.0 |

### Deterministic Calculation Formulas
1. **Repair Scenario:**
   - `co2e_avoided_kg = embodied_manufacturing_co2e_kg - repair_part_and_process_overhead_co2e_kg`
   - `ewaste_mass_diverted_kg = typical_mass_kg` (whole device retained in active service)
2. **Reuse (Secondary Role) Scenario:**
   - `co2e_avoided_kg = embodied_manufacturing_co2e_kg * reuse_displacement_factor`
   - `ewaste_mass_diverted_kg = typical_mass_kg` (retained out of waste stream, contingent on safe battery/electrical status)
3. **Recycle Scenario:**
   - `co2e_avoided_kg = recycle_net_co2e_credit_kg` (material recovery credit only; functional assembly value is lost)
   - `ewaste_mass_recovered_kg = typical_mass_kg * recycle_mass_recovery_fraction`

## 2. Explicit Assumptions & Limitations
- **Replacement Displacement Assumption:** Repair carbon savings assume repairing the device avoids or defers manufacturing a comparable new replacement device.
- **No Hidden Board Faults:** Single-module repair overhead (`8 kg CO2e` smartphone / `22 kg CO2e` laptop) assumes the logic board/SoC does not also require replacement.
- **Regional Grid & Transport Variance:** Actual repair logistics and recycling smelter energy intensity vary by region and grid mix.
