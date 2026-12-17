"""Workflow tests for LangGraph Master Orchestrator, retries, clarification, and Hindsight memory."""

from __future__ import annotations

import uuid
from pathlib import Path

import pytest

from agents.orchestrator import _invoke_agent_with_retry, run_repairloop_workflow
from backend.schemas.agent_contract import AgentOutputContract
import services.memory_service as memory_service
from services.memory_service import recall_user_and_device_memory, store_repair_outcome


@pytest.fixture(autouse=True)
def isolated_memory_store(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Isolate Hindsight local fallback JSON and disable remote calls during unit tests."""
    monkeypatch.setattr(memory_service, "_LOCAL_STORE_PATH", tmp_path / "memory_fallback.json")
    monkeypatch.delenv("HINDSIGHT_API_KEY", raising=False)
    monkeypatch.setattr(memory_service, "_get_hindsight_config", lambda: (None, memory_service.DEFAULT_HINDSIGHT_BASE_URL))


def test_workflow_happy_path_and_memory_learning_curve() -> None:
    unique_user = f"pytest-user-{uuid.uuid4().hex[:8]}"
    payload = {
        "user_id": unique_user,
        "device_category": "smartphone",
        "brand": "Apple",
        "model": "iPhone 13",
        "symptom_text": "The screen is cracked; touch sometimes does not respond.",
    }

    # Interaction 1 (fresh user -> stores outcome)
    first_report = run_repairloop_workflow(payload)
    assert first_report["status"] == "COMPLETE"
    assert first_report["memory_store_result"]["stored"] is True

    # Interaction 2 (same user -> recalls prior memory)
    second_report = run_repairloop_workflow(payload)
    assert second_report["status"] == "COMPLETE"
    mem_ctx = second_report["memory_context"]
    assert mem_ctx["interaction_count"] >= 1
    assert "Personalized" in mem_ctx["personalization_stage"]


def test_workflow_clarification_loop_on_missing_symptoms() -> None:
    report = run_repairloop_workflow(
        {
            "user_id": "pytest-clarify",
            "device_category": "laptop",
            "brand": "Lenovo",
            "model": "ThinkPad T14",
            "symptom_text": "",
        }
    )
    assert report["status"] == "CLARIFICATION_REQUIRED"
    assert "symptom_text" in report["missing_fields"]


def test_retry_helper_handles_transient_and_permanent_failures() -> None:
    attempts = {"count": 0}

    def flaky_agent(payload: dict) -> AgentOutputContract:
        attempts["count"] += 1
        if attempts["count"] < 2:
            raise RuntimeError("Transient network blip")
        return AgentOutputContract(
            analysis_id=payload["analysis_id"],
            agent_name="FlakyAgent",
            status="SUCCESS",
            findings={"ok": True},
            confidence_or_uncertainty="High",
        )

    recovered = _invoke_agent_with_retry(flaky_agent, "FlakyAgent", "aid-1", {"analysis_id": "aid-1"}, max_retries=2)
    assert recovered.status == "SUCCESS"
    assert attempts["count"] == 2

    def broken_agent(_payload: dict) -> AgentOutputContract:
        raise ValueError("Permanent failure")

    failed = _invoke_agent_with_retry(broken_agent, "BrokenAgent", "aid-2", {"analysis_id": "aid-2"}, max_retries=1)
    assert failed.status == "INCOMPLETE"
    assert any("BrokenAgent failed" in w for w in failed.warnings)


def test_hindsight_memory_service_fallback_roundtrip() -> None:
    uid = f"mem-test-{uuid.uuid4().hex[:6]}"
    before = recall_user_and_device_memory(uid, "Google Pixel 7", "USB-C port loose")
    assert before["interaction_count"] == 0

    store_repair_outcome(
        user_id=uid,
        analysis_result={
            "analysis_id": "aid-mem-1",
            "user_input": {"brand": "Google", "model": "Pixel 7", "symptom_text": "USB-C port loose"},
            "agents": {
                "decision": {"findings": {"recommended_action": "Repair"}},
                "repairability": {"findings": {"diy_skill_level": "Intermediate DIY"}},
            },
        },
    )
    after = recall_user_and_device_memory(uid, "Google Pixel 7", "USB-C port loose")
    assert after["interaction_count"] >= 1
