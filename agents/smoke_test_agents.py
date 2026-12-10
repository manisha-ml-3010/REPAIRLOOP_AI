from __future__ import annotations

from typing import Any, Dict, List

from agents.orchestrator import run_repairloop_workflow
from backend.schemas.agent_contract import AgentOutputContract


def _assert_contract(agent_dict: Dict[str, Any]) -> AgentOutputContract:
    return AgentOutputContract(**agent_dict)


def run_smoke_tests() -> None:
    scenarios: List[Dict[str, Any]] = [
        {
            "name": "1. Cracked smartphone screen (happy path)",
            "input": {
                "device_category": "Smartphone",
                "brand": "Apple",
                "model": "iPhone 13",
                "symptom_text": "The screen is cracked and touch sometimes does not respond.",
                "image_path": "sample_cracked_phone.jpg",
            },
            "expected_status": {"COMPLETE", "PARTIAL"},
            "expect_hazard": False,
        },
        {
            "name": "2. Laptop with swollen battery (safety warning path)",
            "input": {
                "device_category": "Laptop",
                "brand": "Lenovo",
                "model": "ThinkPad T14",
                "symptom_text": "The bottom case is bulging and the battery looks swollen and gets hot.",
            },
            "expected_status": {"COMPLETE", "PARTIAL"},
            "expect_hazard": True,
        },
        {
            "name": "3. Missing required symptom_text (clarification path)",
            "input": {
                "device_category": "Smartphone",
                "brand": "",
                "model": "",
                "symptom_text": "",
            },
            "expected_status": {"CLARIFICATION_REQUIRED"},
            "expect_hazard": False,
        },
        {
            "name": "4. Unknown brand/model with vague symptom (uncertainty path)",
            "input": {
                "device_category": "Laptop",
                "symptom_text": "It is not working properly.",
            },
            "expected_status": {"COMPLETE", "PARTIAL"},
            "expect_hazard": False,
        },
        {
            "name": "5. Liquid spill on smartphone (hazard + recycle/inspect path)",
            "input": {
                "device_category": "Smartphone",
                "brand": "Samsung",
                "model": "Galaxy S22",
                "symptom_text": "Dropped in water, liquid inside charging port, won't turn on.",
            },
            "expected_status": {"COMPLETE", "PARTIAL"},
            "expect_hazard": True,
        },
    ]

    for sc in scenarios:
        report = run_repairloop_workflow(sc["input"])
        status = report.get("status")
        assert status in sc["expected_status"], (
            f"{sc['name']}: expected {sc['expected_status']}, got {status}"
        )

        if status != "CLARIFICATION_REQUIRED":
            assert report.get("validation_errors") == [], (
                f"{sc['name']}: validation_errors={report.get('validation_errors')}"
            )
            agents = report.get("agents", {})
            for key in ("diagnosis", "repairability", "resource", "sustainability", "decision"):
                _assert_contract(agents[key])

            if sc["expect_hazard"]:
                warnings = " ".join(report.get("safety_warnings", [])).lower()
                assert "hazard" in warnings or "technician" in warnings, (
                    f"{sc['name']}: expected safety warning, got {report.get('safety_warnings')}"
                )

        print(f"[PASS] {sc['name']} -> status={status}")


if __name__ == "__main__":
    run_smoke_tests()
    print("All 5 smoke test scenarios passed.")
