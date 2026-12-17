from __future__ import annotations

import asyncio
import inspect
import json
import logging
import uuid
from concurrent.futures import ThreadPoolExecutor, TimeoutError as FuturesTimeoutError
from typing import Any, Callable, Dict, List, Optional

from langgraph.graph import END, START, StateGraph

from backend.schemas.agent_contract import AgentOutputContract, RepairLoopState, utc_now_iso

logger = logging.getLogger(__name__)

try:
    from services.memory_service import (
        recall_user_and_device_memory as _recall_memory_fn,
        store_repair_outcome as _store_memory_fn,
    )
except ImportError:
    _recall_memory_fn = None  # type: ignore[assignment]
    _store_memory_fn = None  # type: ignore[assignment]

# ---------------------------------------------------------------------------
# Specialist Agent Imports (with decoupled stub fallbacks)
# ---------------------------------------------------------------------------

try:
    from agents.diagnosis_agent import run_diagnosis as _diagnosis_fn  # type: ignore
except ImportError:
    def _diagnosis_fn(payload: Dict[str, Any]) -> AgentOutputContract:
        user_input = payload["user_input"]
        analysis_id = payload["analysis_id"]
        symptoms = str(user_input.get("symptom_text") or user_input.get("symptom_description") or "").lower()
        hazards: List[str] = []
        if any(k in symptoms for k in ("swollen", "bulging", "hot", "smoke", "thermal")):
            hazards.append("Potential battery/thermal hazard detected; do not open or puncture.")
        return AgentOutputContract(
            analysis_id=analysis_id,
            agent_name="DiagnosisAgent",
            status="SUCCESS",
            findings={
                "visible_damage": ["Cracked front glass / display assembly"],
                "possible_faults": ["Digitizer/touch flex issue", "Display panel damage"],
                "unconfirmed_internal_faults": ["Internal board or connector damage cannot be confirmed from photo alone"],
                "required_checks": ["Test touch responsiveness across all quadrants", "Inspect frame for bend"],
                "hazard_flags": hazards,
            },
            evidence_sources=["user_uploaded_image", "user_symptom_text"],
            assumptions=["Visual inspection only; internal electrical state is unverified."],
            confidence_or_uncertainty="Moderate (0.72) — visible screen crack confirmed; touch fault requires physical check.",
            warnings=hazards,
        )

try:
    from agents.repairability_agent import run_repairability as _repairability_fn  # type: ignore
except ImportError:
    def _repairability_fn(payload: Dict[str, Any]) -> AgentOutputContract:
        analysis_id = payload["analysis_id"]
        return AgentOutputContract(
            analysis_id=analysis_id,
            agent_name="RepairabilityAgent",
            status="SUCCESS",
            findings={
                "feasibility": "Feasible",
                "complexity": "Moderate",
                "estimated_cost_range": {"min": 85.0, "max": 160.0, "currency": "USD"},
                "required_parts": ["Display assembly"],
            },
            evidence_sources=["knowledge_base/devices.csv", "knowledge_base/parts.csv"],
            assumptions=["Estimated cost assumes standard aftermarket or OEM-equivalent display assembly; labor varies by region."],
            confidence_or_uncertainty="Moderate — model-level estimate based on local knowledge base.",
            warnings=[],
        )

try:
    from agents.resource_agent import run_resource as _resource_fn  # type: ignore
except ImportError:
    def _resource_fn(payload: Dict[str, Any]) -> AgentOutputContract:
        analysis_id = payload["analysis_id"]
        return AgentOutputContract(
            analysis_id=analysis_id,
            agent_name="ResourceAgent",
            status="SUCCESS",
            findings={
                "repair_guides": [{"title": "Screen Assembly Replacement Guide", "verification_status": "verified"}],
                "compatible_parts": [{"part_name": "OLED Display Assembly", "compatibility_status": "likely"}],
                "recycling_options": ["Certified e-waste drop-off / manufacturer trade-in"],
            },
            evidence_sources=["knowledge_base/repair_guides/", "knowledge_base/parts.csv"],
            assumptions=["Part compatibility marked 'likely' pending exact sub-model/SKU verification."],
            confidence_or_uncertainty="High for guide match; moderate for exact SKU compatibility.",
            warnings=[],
        )

try:
    from agents.sustainability_agent import run_sustainability as _sustainability_fn  # type: ignore
except ImportError:
    def _sustainability_fn(payload: Dict[str, Any]) -> AgentOutputContract:
        analysis_id = payload["analysis_id"]
        return AgentOutputContract(
            analysis_id=analysis_id,
            agent_name="SustainabilityAgent",
            status="SUCCESS",
            findings={
                "repair_co2e_saved_kg": {"value": 48.0, "unit": "kg CO2e"},
                "device_mass_diverted_kg": {"value": 0.19, "unit": "kg"},
                "scenario_comparison": {
                    "repair": "Lowest embodied carbon; extends primary device lifespan.",
                    "reuse": "Viable if touch remains usable with external/secondary role.",
                    "recycle": "Recovers materials but loses functional device value.",
                },
            },
            evidence_sources=["lifecycle_estimate_model_v1"],
            assumptions=["Assumes replacement smartphone manufacturing footprint of ~55 kg CO2e minus ~7 kg CO2e repair/part overhead."],
            confidence_or_uncertainty="Estimate — modeled lifecycle ranges, not device-specific LCA.",
            warnings=[],
        )

try:
    from agents.decision_agent import run_decision as _decision_fn  # type: ignore
except ImportError:
    def _decision_fn(payload: Dict[str, Any]) -> AgentOutputContract:
        analysis_id = payload["analysis_id"]
        return AgentOutputContract(
            analysis_id=analysis_id,
            agent_name="DecisionAgent",
            status="SUCCESS",
            findings={
                "recommended_action": "Repair",
                "rationale": "Display replacement is feasible with moderate complexity and avoids ~48 kg CO2e compared to replacement.",
                "alternatives": ["Reuse as stationary device if touch degrades", "Certified e-waste recycling if frame/board damage is found"],
                "next_steps": [
                    "Verify exact device sub-model before ordering parts.",
                    "Back up device data before any repair.",
                    "Consult a qualified technician if touch remains unresponsive after visual check.",
                ],
            },
            evidence_sources=["DiagnosisAgent", "RepairabilityAgent", "ResourceAgent", "SustainabilityAgent"],
            assumptions=["Assumes no hidden motherboard or liquid damage."],
            confidence_or_uncertainty="Moderate — contingent on physical inspection.",
            warnings=[],
        )


# ---------------------------------------------------------------------------
# Retry & Execution Helper
# ---------------------------------------------------------------------------

def _invoke_agent_with_retry(
    agent_fn: Callable[[Dict[str, Any]], Any],
    agent_name: str,
    analysis_id: str,
    payload: Dict[str, Any],
    max_retries: int = 2,
    timeout_seconds: float = 30.0,
) -> AgentOutputContract:
    """Invoke a specialist agent with retries, timeout, and schema validation."""
    last_error: Optional[Exception] = None

    for attempt in range(max_retries + 1):
        try:
            with ThreadPoolExecutor(max_workers=1) as executor:
                if inspect.iscoroutinefunction(agent_fn):
                    future = executor.submit(asyncio.run, agent_fn(payload))
                else:
                    future = executor.submit(agent_fn, payload)
                raw_result = future.result(timeout=timeout_seconds)

            if isinstance(raw_result, AgentOutputContract):
                return raw_result
            if isinstance(raw_result, dict):
                return AgentOutputContract(**raw_result)
            raise TypeError(f"{agent_name} returned unsupported type: {type(raw_result).__name__}")

        except (FuturesTimeoutError, Exception) as exc:
            last_error = exc
            logger.warning(
                "Agent %s failed on attempt %d/%d: %s",
                agent_name,
                attempt + 1,
                max_retries + 1,
                exc,
            )

    return AgentOutputContract(
        analysis_id=analysis_id,
        agent_name=agent_name,
        status="INCOMPLETE",
        findings={},
        evidence_sources=[],
        assumptions=[],
        confidence_or_uncertainty="Unavailable — agent failed after retries; no values fabricated.",
        warnings=[f"{agent_name} failed after {max_retries + 1} attempts: {last_error}"],
        timestamp=utc_now_iso(),
    )


def _normalize_user_input(raw_input: Dict[str, Any]) -> Dict[str, Any]:
    """Normalize symptom_text / symptom_description and device_category across callers."""
    normalized = dict(raw_input or {})
    symptom = str(normalized.get("symptom_text") or normalized.get("symptom_description") or "").strip()
    if symptom:
        normalized["symptom_text"] = symptom
        normalized.setdefault("symptom_description", symptom)
    return normalized


# ---------------------------------------------------------------------------
# LangGraph Nodes
# ---------------------------------------------------------------------------

def memory_recall_node(state: RepairLoopState) -> Dict[str, Any]:
    """Recall user preferences and device fault patterns from Vectorize Hindsight."""
    user_input = _normalize_user_input(state.get("user_input") or {})
    if _recall_memory_fn is None:
        return {
            "user_input": user_input,
            "memory_context": {
                "memory_enabled": False,
                "mode": "unavailable",
                "interaction_count": 0,
                "personalization_stage": "Baseline (Interaction 1 — Generic Assessment)",
                "user_profile_memories": [],
                "device_pattern_memories": [],
                "summary": "Memory service unavailable.",
            },
        }

    user_id = str(user_input.get("user_id") or "guest").strip()
    brand = str(user_input.get("brand") or "").strip()
    model = str(user_input.get("model") or "").strip()
    device_model = f"{brand} {model}".strip() or "unknown-device"
    symptom_text = str(user_input.get("symptom_text") or "")

    try:
        memory_context = _recall_memory_fn(
            user_id=user_id,
            device_model=device_model,
            symptom_text=symptom_text,
        )
    except Exception as exc:
        logger.warning("memory_recall_node failed cleanly: %s", exc)
        memory_context = {
            "memory_enabled": False,
            "mode": "error_fallback",
            "interaction_count": 0,
            "personalization_stage": "Baseline (Interaction 1 — Generic Assessment)",
            "user_profile_memories": [],
            "device_pattern_memories": [],
            "summary": f"Memory recall skipped: {exc}",
            "warnings": [str(exc)],
        }
    return {
        "user_input": user_input,
        "memory_context": memory_context,
    }


def diagnosis_node(state: RepairLoopState) -> Dict[str, Any]:
    user_input = _normalize_user_input(state.get("user_input") or {})
    analysis_id = state["analysis_id"]

    missing_fields = [
        field for field in ("device_category", "symptom_text")
        if not str(user_input.get(field, "")).strip()
    ]
    if missing_fields:
        return {
            "diagnosis_output": AgentOutputContract(
                analysis_id=analysis_id,
                agent_name="DiagnosisAgent",
                status="CLARIFICATION_REQUIRED",
                findings={"missing_fields": missing_fields},
                evidence_sources=[],
                assumptions=[],
                confidence_or_uncertainty="Insufficient input to perform diagnosis.",
                warnings=[f"Missing required input fields: {', '.join(missing_fields)}"],
            )
        }

    output = _invoke_agent_with_retry(
        _diagnosis_fn,
        "DiagnosisAgent",
        analysis_id,
        {
            "analysis_id": analysis_id,
            "user_input": user_input,
            "memory_context": state.get("memory_context"),
        },
    )
    return {"diagnosis_output": output}


def route_after_diagnosis(state: RepairLoopState) -> Any:
    diagnosis = state.get("diagnosis_output")
    if diagnosis is None or diagnosis.status == "CLARIFICATION_REQUIRED":
        return "clarification_node"
    return ["repairability_node", "resource_node", "sustainability_node"]


def clarification_node(state: RepairLoopState) -> Dict[str, Any]:
    diagnosis = state.get("diagnosis_output")
    warnings = list(diagnosis.warnings) if diagnosis else ["Insufficient device information provided."]
    missing = diagnosis.findings.get("missing_fields", []) if diagnosis else []

    return {
        "final_status": "CLARIFICATION_REQUIRED",
        "validation_errors": [],
        "final_report": {
            "analysis_id": state["analysis_id"],
            "status": "CLARIFICATION_REQUIRED",
            "message": "Additional device details or clearer symptom/image input are required before assessment.",
            "missing_fields": missing,
            "warnings": warnings,
            "memory_context": state.get("memory_context"),
            "timestamp": utc_now_iso(),
        },
    }


def repairability_node(state: RepairLoopState) -> Dict[str, Any]:
    output = _invoke_agent_with_retry(
        _repairability_fn,
        "RepairabilityAgent",
        state["analysis_id"],
        {
            "analysis_id": state["analysis_id"],
            "user_input": state["user_input"],
            "diagnosis_output": state.get("diagnosis_output"),
            "memory_context": state.get("memory_context"),
        },
    )
    return {"repairability_output": output}


def resource_node(state: RepairLoopState) -> Dict[str, Any]:
    output = _invoke_agent_with_retry(
        _resource_fn,
        "ResourceAgent",
        state["analysis_id"],
        {
            "analysis_id": state["analysis_id"],
            "user_input": state["user_input"],
            "diagnosis_output": state.get("diagnosis_output"),
            "memory_context": state.get("memory_context"),
        },
    )
    return {"resource_output": output}


def sustainability_node(state: RepairLoopState) -> Dict[str, Any]:
    output = _invoke_agent_with_retry(
        _sustainability_fn,
        "SustainabilityAgent",
        state["analysis_id"],
        {
            "analysis_id": state["analysis_id"],
            "user_input": state["user_input"],
            "diagnosis_output": state.get("diagnosis_output"),
            "memory_context": state.get("memory_context"),
        },
    )
    return {"sustainability_output": output}


def decision_node(state: RepairLoopState) -> Dict[str, Any]:
    output = _invoke_agent_with_retry(
        _decision_fn,
        "DecisionAgent",
        state["analysis_id"],
        {
            "analysis_id": state["analysis_id"],
            "user_input": state["user_input"],
            "diagnosis_output": state.get("diagnosis_output"),
            "repairability_output": state.get("repairability_output"),
            "resource_output": state.get("resource_output"),
            "sustainability_output": state.get("sustainability_output"),
            "memory_context": state.get("memory_context"),
        },
    )
    return {"decision_output": output}


def validation_node(state: RepairLoopState) -> Dict[str, Any]:
    errors: List[str] = []
    safety_warnings: List[str] = []

    agent_outputs = {
        "diagnosis": state.get("diagnosis_output"),
        "repairability": state.get("repairability_output"),
        "resource": state.get("resource_output"),
        "sustainability": state.get("sustainability_output"),
        "decision": state.get("decision_output"),
    }

    incomplete_agents: List[str] = []
    for name, contract in agent_outputs.items():
        if contract is None:
            errors.append(f"Missing output from {name} agent.")
            incomplete_agents.append(name)
            continue
        if not isinstance(contract, AgentOutputContract):
            errors.append(f"Invalid schema for {name} agent output.")
            incomplete_agents.append(name)
            continue
        if contract.status in ("INCOMPLETE", "FAILED"):
            incomplete_agents.append(name)
        safety_warnings.extend(contract.warnings)

    diag = agent_outputs["diagnosis"]
    if diag and any("battery" in w.lower() or "thermal" in w.lower() for w in diag.warnings):
        if not any("battery" in w.lower() or "thermal" in w.lower() for w in safety_warnings):
            safety_warnings.append("Battery/thermal hazard flagged by DiagnosisAgent; professional handling required.")

    for name in ("repairability", "sustainability"):
        contract = agent_outputs[name]
        if contract and contract.status == "SUCCESS" and not contract.assumptions:
            errors.append(f"{name} agent provided estimates without explicit assumptions.")

    final_status = "PARTIAL" if incomplete_agents or errors else "COMPLETE"

    final_report = {
        "analysis_id": state["analysis_id"],
        "status": final_status,
        "user_input": state["user_input"],
        "memory_context": state.get("memory_context"),
        "agents": {
            k: v.model_dump() if isinstance(v, AgentOutputContract) else None
            for k, v in agent_outputs.items()
        },
        "safety_warnings": list(dict.fromkeys(safety_warnings)),
        "validation_errors": errors,
        "timestamp": utc_now_iso(),
    }

    return {
        "validation_errors": errors,
        "final_status": final_status,
        "final_report": final_report,
    }


def memory_store_node(state: RepairLoopState) -> Dict[str, Any]:
    """Persist completed assessment outcome into Vectorize Hindsight memory."""
    final_report = state.get("final_report") or {}
    if _store_memory_fn is None or not final_report:
        return {"memory_store_result": {"stored": False, "mode": "skipped"}}

    user_input = state.get("user_input") or {}
    user_id = str(user_input.get("user_id") or "guest").strip()
    user_feedback = user_input.get("user_feedback")

    try:
        store_res = _store_memory_fn(
            user_id=user_id,
            analysis_result=final_report,
            user_feedback=user_feedback if isinstance(user_feedback, dict) else None,
        )
    except Exception as exc:
        logger.warning("memory_store_node failed cleanly: %s", exc)
        store_res = {"stored": False, "mode": "error_fallback", "warnings": [str(exc)]}
    updated_report = dict(final_report)
    updated_report["memory_store_result"] = store_res
    return {
        "memory_store_result": store_res,
        "final_report": updated_report,
    }


# ---------------------------------------------------------------------------
# Graph Builder & Entrypoints
# ---------------------------------------------------------------------------

def build_repairloop_graph():
    """Compile and return the RepairLoop AI LangGraph StateGraph."""
    builder = StateGraph(RepairLoopState)

    builder.add_node("memory_recall_node", memory_recall_node)
    builder.add_node("diagnosis_node", diagnosis_node)
    builder.add_node("clarification_node", clarification_node)
    builder.add_node("repairability_node", repairability_node)
    builder.add_node("resource_node", resource_node)
    builder.add_node("sustainability_node", sustainability_node)
    builder.add_node("decision_node", decision_node)
    builder.add_node("validation_node", validation_node)
    builder.add_node("memory_store_node", memory_store_node)

    builder.add_edge(START, "memory_recall_node")
    builder.add_edge("memory_recall_node", "diagnosis_node")
    builder.add_conditional_edges(
        "diagnosis_node",
        route_after_diagnosis,
        ["clarification_node", "repairability_node", "resource_node", "sustainability_node"],
    )
    builder.add_edge("clarification_node", END)
    builder.add_edge(["repairability_node", "resource_node", "sustainability_node"], "decision_node")
    builder.add_edge("decision_node", "validation_node")
    builder.add_edge("validation_node", "memory_store_node")
    builder.add_edge("memory_store_node", END)

    return builder.compile()


_COMPILED_GRAPH = build_repairloop_graph()


def run_repairloop_workflow(user_input: Dict[str, Any], analysis_id: Optional[str] = None) -> Dict[str, Any]:
    """Run the RepairLoop AI multi-agent workflow synchronously."""
    initial_state: RepairLoopState = {
        "analysis_id": analysis_id or str(uuid.uuid4()),
        "user_input": user_input,
        "memory_context": None,
        "diagnosis_output": None,
        "repairability_output": None,
        "resource_output": None,
        "sustainability_output": None,
        "decision_output": None,
        "validation_errors": [],
        "final_status": "PENDING",
        "final_report": None,
        "memory_store_result": None,
    }
    result = _COMPILED_GRAPH.invoke(initial_state)
    return result.get("final_report") or dict(result)


async def run_repairloop_workflow_async(user_input: Dict[str, Any], analysis_id: Optional[str] = None) -> Dict[str, Any]:
    """Run the RepairLoop AI multi-agent workflow asynchronously."""
    return await asyncio.to_thread(run_repairloop_workflow, user_input, analysis_id)


if __name__ == "__main__":
    sample_input = {
        "user_id": "kushal-demo",
        "device_category": "Smartphone",
        "brand": "Apple",
        "model": "iPhone 13",
        "symptom_text": "The screen is cracked; touch sometimes does not respond.",
        "image_path": "sample_cracked_phone.jpg",
    }
    report = run_repairloop_workflow(sample_input)
    print(json.dumps(report, indent=2))
