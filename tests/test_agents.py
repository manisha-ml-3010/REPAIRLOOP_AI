"""Unit tests for RepairLoop AI specialist agents and AgentOutputContract validation."""

from __future__ import annotations

import pytest

from agents.decision_agent import run_decision
from agents.diagnosis_agent import run_diagnosis
from agents.repairability_agent import run_repairability
from agents.resource_agent import run_resource
from agents.sustainability_agent import run_sustainability
from backend.schemas.agent_contract import AgentOutputContract


def test_diagnosis_agent_contract_and_hazards() -> None:
    out = run_diagnosis(
        {
            "analysis_id": "test-diag-1",
            "user_input": {
                "device_category": "laptop",
                "brand": "Lenovo",
                "model": "ThinkPad T14",
                "symptom_text": "Battery is swollen and chassis feels hot.",
            },
        }
    )
    assert isinstance(out, AgentOutputContract)
    assert out.status == "SUCCESS"
    assert len(out.warnings) >= 1
    assert any("battery" in w.lower() or "thermal" in w.lower() for w in out.warnings)
    assert len(out.findings["unconfirmed_internal_faults"]) >= 1


def test_diagnosis_agent_clarification_when_missing_fields() -> None:
    out = run_diagnosis(
        {
            "analysis_id": "test-diag-2",
            "user_input": {"device_category": "smartphone", "symptom_text": ""},
        }
    )
    assert out.status == "CLARIFICATION_REQUIRED"
    assert "symptom_text" in out.findings["missing_fields"]


def test_all_five_agents_produce_valid_contracts() -> None:
    user_input = {
        "device_category": "smartphone",
        "brand": "Apple",
        "model": "iPhone 13",
        "symptom_text": "Cracked screen with intermittent touch failure",
    }
    diag = run_diagnosis({"analysis_id": "test-all-1", "user_input": user_input})
    rep = run_repairability({"analysis_id": "test-all-1", "user_input": user_input, "diagnosis_output": diag})
    res = run_resource({"analysis_id": "test-all-1", "user_input": user_input, "diagnosis_output": diag})
    sus = run_sustainability({"analysis_id": "test-all-1", "user_input": user_input, "diagnosis_output": diag})
    dec = run_decision(
        {
            "analysis_id": "test-all-1",
            "user_input": user_input,
            "diagnosis_output": diag,
            "repairability_output": rep,
            "resource_output": res,
            "sustainability_output": sus,
        }
    )

    for contract in (diag, rep, res, sus, dec):
        assert isinstance(contract, AgentOutputContract)
        assert contract.analysis_id == "test-all-1"
        assert contract.confidence_or_uncertainty
        assert len(contract.assumptions) >= 1
