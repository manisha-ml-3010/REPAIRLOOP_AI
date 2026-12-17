"""Seed SQLite catalog and Hindsight Memory profiles for HackwithHyderabad 4.0 Demo."""

from __future__ import annotations

import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from backend.database.seed import seed_database
from services.memory_service import recall_user_and_device_memory, store_repair_outcome


def main() -> None:
    print("1. Seeding SQLite verified catalog (devices, parts, guides)...")
    seed_database()

    print("2. Seeding Profile B ('priya-returning' — Interaction 5+) in Hindsight...")
    priya_interactions = [
        {
            "analysis_id": "seed-priya-01",
            "user_input": {
                "brand": "Lenovo",
                "model": "ThinkPad T14 Gen 2",
                "symptom_text": "Battery drains rapidly and shuts down at 30%",
            },
            "agents": {
                "decision": {"findings": {"recommended_action": "Repair"}},
                "repairability": {"findings": {"diy_skill_level": "Beginner DIY"}},
            },
            "feedback": {
                "outcome": "Successfully replaced 50Wh battery; prefers beginner-friendly DIY under $80 and values CO2e savings.",
            },
        },
        {
            "analysis_id": "seed-priya-02",
            "user_input": {
                "brand": "Google",
                "model": "Pixel 7",
                "symptom_text": "USB-C charging port loose and intermittent",
            },
            "agents": {
                "decision": {"findings": {"recommended_action": "Repair"}},
                "repairability": {"findings": {"diy_skill_level": "Beginner DIY"}},
            },
            "feedback": {
                "outcome": "Cleaned lint and replaced $29.50 USB-C daughterboard; budget-conscious under $80.",
            },
        },
        {
            "analysis_id": "seed-priya-03",
            "user_input": {
                "brand": "Apple",
                "model": "iPhone 13",
                "symptom_text": "Lower display glass cracked with touch dead zone",
            },
            "agents": {
                "decision": {"findings": {"recommended_action": "Repair"}},
                "repairability": {"findings": {"diy_skill_level": "Intermediate DIY"}},
            },
            "feedback": {
                "outcome": "Verified Face ID flex before ordering OLED assembly; saved ~48 kg CO2e.",
            },
        },
        {
            "analysis_id": "seed-priya-04",
            "user_input": {
                "brand": "Dell",
                "model": "XPS 13",
                "symptom_text": "Battery health degraded below 55%",
            },
            "agents": {
                "decision": {"findings": {"recommended_action": "Repair"}},
                "repairability": {"findings": {"diy_skill_level": "Beginner DIY"}},
            },
            "feedback": {
                "outcome": "Replaced 52Wh battery pack under $80; prioritized embodied CO2e avoidance.",
            },
        },
        {
            "analysis_id": "seed-priya-05",
            "user_input": {
                "brand": "Apple",
                "model": "iPhone 11",
                "symptom_text": "Cracked LCD screen after desk drop",
            },
            "agents": {
                "decision": {"findings": {"recommended_action": "Repair"}},
                "repairability": {"findings": {"diy_skill_level": "Beginner DIY"}},
            },
            "feedback": {
                "outcome": "Replaced $58 LCD assembly DIY under $80 budget; avoided premature replacement.",
            },
        },
    ]

    for item in priya_interactions:
        res = store_repair_outcome(
            user_id="priya-returning",
            analysis_result=item,
            user_feedback=item["feedback"],
        )
        print(f"   Stored {item['analysis_id']} -> mode={res['mode']}, stored={res['stored']}")

    print("\n3. Comparing Recall: Profile A ('alex-first-time') vs. Profile B ('priya-returning')...")
    alex_recall = recall_user_and_device_memory(
        user_id="alex-first-time",
        device_model="Unknown Brand",
        symptom_text="Screen is cracked in the top-right corner",
    )
    priya_recall = recall_user_and_device_memory(
        user_id="priya-returning",
        device_model="Apple iPhone 13",
        symptom_text="Screen is cracked in the top-right corner; touch sometimes stops responding",
    )

    print("Profile A (alex-first-time):", json.dumps({
        "mode": alex_recall["mode"],
        "interaction_count": alex_recall["interaction_count"],
        "stage": alex_recall["personalization_stage"],
        "summary": alex_recall["summary"],
    }, indent=2))
    print("Profile B (priya-returning):", json.dumps({
        "mode": priya_recall["mode"],
        "interaction_count": priya_recall["interaction_count"],
        "stage": priya_recall["personalization_stage"],
        "skill": priya_recall["preferred_skill_level"],
        "budget": priya_recall["preferred_budget_tier"],
        "summary": priya_recall["summary"],
    }, indent=2))


if __name__ == "__main__":
    main()
