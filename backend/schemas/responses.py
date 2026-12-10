from __future__ import annotations

from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel, Field

from backend.schemas.agent_contract import AgentOutputContract, NumericEstimate, utc_now_iso
from backend.schemas.requests import DeviceCategory

CompatibilityStatus = Literal["verified", "likely", "unknown", "incompatible"]
RecommendedAction = Literal["REPAIR", "REUSE", "RECYCLE", "CLARIFICATION_REQUIRED", "PENDING"]


class PartResourceResponse(BaseModel):
    """Structured part record returned by /api/v1/resources/parts."""

    part_id: int
    device_model: str
    part_name: str
    compatibility_status: CompatibilityStatus = "unknown"
    price: Optional[NumericEstimate] = None
    currency: Optional[str] = None
    supplier: Optional[str] = None
    source: str
    date_checked: str


class GuideResourceResponse(BaseModel):
    """Structured repair guide record returned by /api/v1/resources/guides."""

    guide_id: int
    device_model: str
    issue: str
    procedure_summary: str
    source_url: Optional[str] = None
    date_checked: str


class ResourceQueryResponse(BaseModel):
    """Combined response for resource endpoints (SQLite + optional LlamaIndex)."""

    query: Optional[str] = None
    sqlite_results: List[Dict[str, Any]] = Field(default_factory=list)
    knowledge_base_results: List[Dict[str, Any]] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)


class AnalysisResponse(BaseModel):
    """Structured assessment report returned by /api/v1/analyze and /api/v1/analysis/{id}."""

    analysis_id: str
    status: str
    device_category: DeviceCategory
    brand: Optional[str] = None
    model: Optional[str] = None
    confirmed_facts: Dict[str, Any] = Field(
        default_factory=dict,
        description="Verified facts directly observed from user input, image metadata, or verified records.",
    )
    model_estimates: Dict[str, Any] = Field(
        default_factory=dict,
        description="Model-generated hypotheses, cost estimates, and sustainability projections.",
    )
    agent_outputs: Dict[str, AgentOutputContract] = Field(default_factory=dict)
    final_recommendation: RecommendedAction = "PENDING"
    warnings: List[str] = Field(default_factory=list)
    created_at: str = Field(default_factory=utc_now_iso)
