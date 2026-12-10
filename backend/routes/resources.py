from __future__ import annotations

from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from backend.database.connection import get_db
from backend.database.models import Guide, Part
from backend.schemas.agent_contract import NumericEstimate
from backend.schemas.responses import (
    CompatibilityStatus,
    GuideResourceResponse,
    PartResourceResponse,
    ResourceQueryResponse,
)
from backend.services.local_retrieval import query_repair_guides

router = APIRouter(prefix="/api/v1/resources", tags=["resources"])


@router.get("/parts", response_model=ResourceQueryResponse)
def list_parts(
    device_model: Optional[str] = Query(default=None),
    compatibility_status: Optional[CompatibilityStatus] = Query(default=None),
    q: Optional[str] = Query(default=None, description="Optional search text for part name."),
    db: Session = Depends(get_db),
) -> ResourceQueryResponse:
    """Query replacement parts from SQLite with source and date_checked metadata."""
    query = db.query(Part)
    if device_model:
        query = query.filter(Part.device_model.ilike(f"%{device_model}%"))
    if compatibility_status:
        query = query.filter(Part.compatibility_status == compatibility_status)
    if q:
        query = query.filter(Part.part_name.ilike(f"%{q}%"))

    rows = query.all()
    sqlite_results = []
    for row in rows:
        price_estimate = None
        if row.price is not None and row.currency:
            price_estimate = NumericEstimate(
                value=row.price,
                unit=row.currency,
                provenance=row.source,
                is_estimate=True,
            )
        sqlite_results.append(
            PartResourceResponse(
                part_id=row.part_id,
                device_model=row.device_model,
                part_name=row.part_name,
                compatibility_status=row.compatibility_status,  # type: ignore[arg-type]
                price=price_estimate,
                currency=row.currency,
                supplier=row.supplier,
                source=row.source,
                date_checked=row.date_checked,
            ).model_dump()
        )

    return ResourceQueryResponse(
        query=q,
        sqlite_results=sqlite_results,
        knowledge_base_results=[],
        warnings=[],
    )


@router.get("/guides", response_model=ResourceQueryResponse)
def list_guides(
    device_model: Optional[str] = Query(default=None),
    q: Optional[str] = Query(default=None, description="Optional search text for guides or knowledge base."),
    use_kb: bool = Query(default=False, description="Also query local knowledge_base/repair_guides/ via LlamaIndex."),
    db: Session = Depends(get_db),
) -> ResourceQueryResponse:
    """Query repair guides from SQLite and optionally local knowledge_base/repair_guides/."""
    query = db.query(Guide)
    if device_model:
        query = query.filter(Guide.device_model.ilike(f"%{device_model}%"))
    if q:
        query = query.filter(Guide.issue.ilike(f"%{q}%"))

    rows = query.all()
    sqlite_results = [
        GuideResourceResponse(
            guide_id=row.guide_id,
            device_model=row.device_model,
            issue=row.issue,
            procedure_summary=row.procedure_summary,
            source_url=row.source_url,
            date_checked=row.date_checked,
        ).model_dump()
        for row in rows
    ]

    kb_results: List[Dict[str, Any]] = []
    warnings: List[str] = []
    if use_kb and q:
        kb_results, warnings = query_repair_guides(q)
    elif use_kb and not q:
        warnings.append("Provide query parameter 'q' to run a LlamaIndex knowledge_base/ search.")

    return ResourceQueryResponse(
        query=q,
        sqlite_results=sqlite_results,
        knowledge_base_results=kb_results,
        warnings=warnings,
    )
