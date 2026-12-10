from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, List, Literal, Optional, TypedDict

from pydantic import BaseModel, Field

AgentStatus = Literal["SUCCESS", "INCOMPLETE", "CLARIFICATION_REQUIRED", "FAILED"]


def utc_now_iso() -> str:
    """Return current UTC timestamp in ISO 8601 format."""
    return datetime.now(timezone.utc).isoformat()


class AgentOutputContract(BaseModel):
    """Shared inter-agent output contract for all RepairLoop AI specialist agents."""

    analysis_id: str
    agent_name: str
    status: AgentStatus
    findings: Dict[str, Any] = Field(default_factory=dict)
    evidence_sources: List[str] = Field(default_factory=list)
    assumptions: List[str] = Field(default_factory=list)
    confidence_or_uncertainty: str
    warnings: List[str] = Field(default_factory=list)
    timestamp: str = Field(default_factory=utc_now_iso)


class RepairLoopState(TypedDict):
    """LangGraph shared state for the RepairLoop AI orchestration pipeline."""

    analysis_id: str
    user_input: Dict[str, Any]
    diagnosis_output: Optional[AgentOutputContract]
    repairability_output: Optional[AgentOutputContract]
    resource_output: Optional[AgentOutputContract]
    sustainability_output: Optional[AgentOutputContract]
    decision_output: Optional[AgentOutputContract]
    validation_errors: List[str]
    final_status: str
    final_report: Optional[Dict[str, Any]]
