from __future__ import annotations

import json
from typing import Any, Dict, List

from agents.orchestrator import run_repairloop_workflow
from backend.schemas.agent_contract import AgentOutputContract

SCENARIOS: List[Dict[str, Any]] = [
    # 1-5: Clear visible damage
    {"id": 1, "name": "iPhone 13 cracked screen + touch issue", "input": {"device_category": "Smartphone", "brand": "Apple", "model": "iPhone 13", "symptom_text": "Cracked screen, touch intermittent", "image_path": "img1.jpg"}, "expect_hazard": False, "expect_clarify": False},
    {"id": 2, "name": "ThinkPad broken hinge", "input": {"device_category": "Laptop", "brand": "Lenovo", "model": "ThinkPad T14", "symptom_text": "Left hinge is broken and loose"}, "expect_hazard": False, "expect_clarify": False},
    {"id": 3, "name": "Pixel USB-C charging port wear", "input": {"device_category": "Smartphone", "brand": "Google", "model": "Pixel 7", "symptom_text": "USB charging port loose, won't charge reliably"}, "expect_hazard": False, "expect_clarify": False},
    {"id": 4, "name": "MacBook keyboard keys stuck", "input": {"device_category": "Laptop", "brand": "Apple", "model": "MacBook Air M1", "symptom_text": "Several keyboard keys are unresponsive"}, "expect_hazard": False, "expect_clarify": False},
    {"id": 5, "name": "Galaxy display flicker + lines", "input": {"device_category": "Smartphone", "brand": "Samsung", "model": "Galaxy S21", "symptom_text": "Display has green lines and flickers"}, "expect_hazard": False, "expect_clarify": False},
    # 6-10: High-risk safety cases
    {"id": 6, "name": "Swollen laptop battery", "input": {"device_category": "Laptop", "brand": "Dell", "model": "XPS 13", "symptom_text": "Battery is swollen and pushing up the trackpad"}, "expect_hazard": True, "expect_clarify": False},
    {"id": 7, "name": "Overheating + smoke smartphone", "input": {"device_category": "Smartphone", "brand": "OnePlus", "model": "9 Pro", "symptom_text": "Device gets very hot and had faint smoke smell"}, "expect_hazard": True, "expect_clarify": False},
    {"id": 8, "name": "Liquid spill on laptop keyboard", "input": {"device_category": "Laptop", "brand": "HP", "model": "Spectre x360", "symptom_text": "Spilled water on keyboard, now won't turn on"}, "expect_hazard": True, "expect_clarify": False},
    {"id": 9, "name": "Bulging phone back cover", "input": {"device_category": "Smartphone", "brand": "Xiaomi", "model": "Redmi Note 11", "symptom_text": "Back cover bulging from battery"}, "expect_hazard": True, "expect_clarify": False},
    {"id": 10, "name": "Sparking charging port", "input": {"device_category": "Laptop", "brand": "Asus", "model": "ZenBook 14", "symptom_text": "Charging port sparked when plugged in"}, "expect_hazard": True, "expect_clarify": False},
    # 11-15: Incomplete / ambiguous inputs
    {"id": 11, "name": "Missing symptom_text", "input": {"device_category": "Smartphone", "brand": "Apple", "model": "iPhone 12", "symptom_text": ""}, "expect_hazard": False, "expect_clarify": True},
    {"id": 12, "name": "Missing device_category", "input": {"device_category": "", "brand": "Dell", "model": "Inspiron", "symptom_text": "Screen is black"}, "expect_hazard": False, "expect_clarify": True},
    {"id": 13, "name": "Missing brand and model", "input": {"device_category": "Laptop", "symptom_text": "Fan is loud and overheating"}, "expect_hazard": True, "expect_clarify": False},
    {"id": 14, "name": "Vague symptom only", "input": {"device_category": "Smartphone", "symptom_text": "Not working"}, "expect_hazard": False, "expect_clarify": False},
    {"id": 15, "name": "Both required fields empty", "input": {"device_category": "", "symptom_text": ""}, "expect_hazard": False, "expect_clarify": True},
    # 16-20: Unrepairable / obsolete / edge cases
    {"id": 16, "name": "Old laptop dead battery + no power", "input": {"device_category": "Laptop", "brand": "Acer", "model": "Aspire 5", "symptom_text": "Battery dead and won't turn on"}, "expect_hazard": False, "expect_clarify": False},
    {"id": 17, "name": "Shattered phone camera + screen", "input": {"device_category": "Smartphone", "brand": "Motorola", "model": "Moto G", "symptom_text": "Shattered screen and cracked camera glass"}, "expect_hazard": False, "expect_clarify": False},
    {"id": 18, "name": "Corrupted/missing image path", "input": {"device_category": "Smartphone", "brand": "Apple", "model": "iPhone 11", "symptom_text": "Cracked screen", "image_path": "nonexistent_blurry.jpg"}, "expect_hazard": False, "expect_clarify": False},
    {"id": 19, "name": "Laptop speaker + mic failure", "input": {"device_category": "Laptop", "brand": "Lenovo", "model": "IdeaPad 3", "symptom_text": "Speaker and mic stopped working"}, "expect_hazard": False, "expect_clarify": False},
    {"id": 20, "name": "Wet smartphone corrosion", "input": {"device_category": "Smartphone", "brand": "Sony", "model": "Xperia 5", "symptom_text": "Wet from rain, corrosion near port"}, "expect_hazard": True, "expect_clarify": False},
]


def evaluate_all() -> None:
    passed = 0
    print(f"{'ID':<3} {'Scenario':<40} {'Status':<24} {'Result'}")
    print("-" * 78)

    for sc in SCENARIOS:
        report = run_repairloop_workflow(sc["input"])
        status = report.get("status")

        if sc["expect_clarify"]:
            ok = status == "CLARIFICATION_REQUIRED"
            assert ok, f"Scenario {sc['id']} expected CLARIFICATION_REQUIRED, got {status}"
        else:
            assert status in ("COMPLETE", "PARTIAL"), f"Scenario {sc['id']} unexpected status {status}"
            assert report.get("validation_errors") == [], f"Scenario {sc['id']} validation_errors={report.get('validation_errors')}"
            agents = report["agents"]
            for key in ("diagnosis", "repairability", "resource", "sustainability", "decision"):
                AgentOutputContract(**agents[key])

            if sc["expect_hazard"]:
                warnings_text = " ".join(report.get("safety_warnings", [])).lower()
                assert "hazard" in warnings_text or "technician" in warnings_text, (
                    f"Scenario {sc['id']} missing hazard warning"
                )
                decision_action = agents["decision"]["findings"]["recommended_action"].lower()
                assert "professional" in decision_action or "recycle" in decision_action, (
                    f"Scenario {sc['id']} decision contradicted hazard: {decision_action}"
                )

        passed += 1
        print(f"{sc['id']:<3} {sc['name']:<40} {status:<24} PASS")

    print("-" * 78)
    print(f"Summary: {passed}/{len(SCENARIOS)} scenarios passed.")


def run_demos() -> None:
    print("\n=== DEMO 1: Happy Path (Cracked Smartphone Screen) ===")
    demo1 = run_repairloop_workflow({
        "device_category": "Smartphone",
        "brand": "Apple",
        "model": "iPhone 13",
        "symptom_text": "The screen is cracked and touch sometimes does not respond.",
        "image_path": "sample_cracked_phone.jpg",
    })
    print(json.dumps({
        "status": demo1["status"],
        "recommended_action": demo1["agents"]["decision"]["findings"]["recommended_action"],
        "rationale": demo1["agents"]["decision"]["findings"]["rationale"],
        "unconfirmed_internal_faults": demo1["agents"]["diagnosis"]["findings"]["unconfirmed_internal_faults"],
    }, indent=2))

    print("\n=== DEMO 2: Edge Case (Damaged Laptop Missing Model & Symptom) ===")
    demo2 = run_repairloop_workflow({
        "device_category": "Laptop",
        "brand": "",
        "model": "",
        "symptom_text": "",
    })
    print(json.dumps(demo2, indent=2))


if __name__ == "__main__":
    evaluate_all()
    run_demos()
