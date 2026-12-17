from __future__ import annotations

import io
import os
import tempfile
import uuid
from typing import Any, Dict, Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from agents.orchestrator import run_repairloop_workflow_async
from backend.database.connection import get_db
from backend.database.models import AnalysisSession
from backend.schemas.requests import AnalysisRequest, DeviceCategory
from backend.schemas.responses import AnalysisResponse, RecommendedAction

router = APIRouter(prefix="/api/v1", tags=["analysis"])

ALLOWED_IMAGE_TYPES = {"image/jpeg", "image/png", "image/webp"}
MAX_IMAGE_BYTES = 10 * 1024 * 1024  # 10 MB


def _validate_image_bytes(raw_bytes: bytes, content_type: Optional[str]) -> None:
    """Validate image MIME type, size, integrity, and EXIF orientation."""
    if content_type not in ALLOWED_IMAGE_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported image format '{content_type}'. Supported formats: JPEG, PNG, WEBP.",
        )
    if len(raw_bytes) == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded image file is empty.",
        )
    if len(raw_bytes) > MAX_IMAGE_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_CONTENT_TOO_LARGE,
            detail=f"Image exceeds maximum allowed size of {MAX_IMAGE_BYTES // (1024 * 1024)} MB.",
        )

    try:
        from PIL import Image, ImageOps

        with Image.open(io.BytesIO(raw_bytes)) as img:
            img.verify()
        with Image.open(io.BytesIO(raw_bytes)) as img:
            ImageOps.exif_transpose(img)
    except ImportError:
        is_jpeg = raw_bytes.startswith(b"\xff\xd8\xff")
        is_png = raw_bytes.startswith(b"\x89PNG\r\n\x1a\n")
        is_webp = raw_bytes[:4] == b"RIFF" and raw_bytes[8:12] == b"WEBP"
        if not (is_jpeg or is_png or is_webp):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Uploaded file is corrupted or does not match a valid image header.",
            )
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded image is corrupted or unreadable.",
        )


def _map_recommendation(raw_action: str, workflow_status: str) -> RecommendedAction:
    if workflow_status == "CLARIFICATION_REQUIRED":
        return "CLARIFICATION_REQUIRED"
    upper = raw_action.upper()
    if any(tok in upper for tok in ("PROFESSIONAL", "INSPECTION", "DIAGNOSTIC", "REPAIR")):
        return "REPAIR"
    if "REUSE" in upper:
        return "REUSE"
    if "RECYCLE" in upper:
        return "RECYCLE"
    return "PENDING"


@router.post("/analyze", response_model=AnalysisResponse, status_code=status.HTTP_201_CREATED)
async def create_analysis(
    device_category: DeviceCategory = Form(...),
    symptom_description: str = Form(..., min_length=3, max_length=2000),
    brand: Optional[str] = Form(default=None),
    model: Optional[str] = Form(default=None),
    user_id: str = Form(default="guest"),
    image: Optional[UploadFile] = File(default=None),
    db: Session = Depends(get_db),
) -> AnalysisResponse:
    """Validate input & image, run LangGraph orchestrator + Hindsight memory, and persist session."""
    image_filename: Optional[str] = None
    image_content_type: Optional[str] = None
    image_size_bytes: Optional[int] = None
    temp_image_path: Optional[str] = None

    if image is not None:
        raw_bytes = await image.read()
        _validate_image_bytes(raw_bytes, image.content_type)
        image_filename = image.filename
        image_content_type = image.content_type
        image_size_bytes = len(raw_bytes)
        suffix = os.path.splitext(image_filename or "upload.jpg")[1] or ".jpg"
        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
            tmp.write(raw_bytes)
            temp_image_path = tmp.name

    validated_input = AnalysisRequest(
        device_category=device_category,
        brand=brand,
        model=model,
        symptom_description=symptom_description,
        image_filename=image_filename,
        image_content_type=image_content_type,
        image_size_bytes=image_size_bytes,
    )

    analysis_id = f"rl-{uuid.uuid4().hex[:12]}"
    orchestrator_input: Dict[str, Any] = {
        "user_id": user_id,
        "device_category": validated_input.device_category,
        "brand": validated_input.brand or "",
        "model": validated_input.model or "",
        "symptom_text": validated_input.symptom_description,
        "symptom_description": validated_input.symptom_description,
        "image_path": temp_image_path,
    }

    try:
        report = await run_repairloop_workflow_async(orchestrator_input, analysis_id=analysis_id)
    finally:
        if temp_image_path and os.path.exists(temp_image_path):
            try:
                os.remove(temp_image_path)
            except OSError:
                pass

    agents_dict = report.get("agents") or {}
    decision_findings = (agents_dict.get("decision") or {}).get("findings", {}) if isinstance(agents_dict.get("decision"), dict) else {}
    repairability_findings = (agents_dict.get("repairability") or {}).get("findings", {}) if isinstance(agents_dict.get("repairability"), dict) else {}
    sustainability_findings = (agents_dict.get("sustainability") or {}).get("findings", {}) if isinstance(agents_dict.get("sustainability"), dict) else {}
    diag_findings = (agents_dict.get("diagnosis") or {}).get("findings", {}) if isinstance(agents_dict.get("diagnosis"), dict) else {}

    workflow_status = str(report.get("status", "COMPLETE"))
    final_rec = _map_recommendation(str(decision_findings.get("recommended_action", "")), workflow_status)
    top_warnings = list(report.get("safety_warnings") or report.get("warnings") or [])

    confirmed_facts: Dict[str, Any] = {
        "device_category": validated_input.device_category,
        "brand": validated_input.brand,
        "model": validated_input.model,
        "symptom_description": validated_input.symptom_description,
        "image_uploaded": image is not None,
        "image_filename": image_filename,
        "visible_damage": diag_findings.get("visible_damage", []),
        "unconfirmed_internal_faults": diag_findings.get("unconfirmed_internal_faults", []),
        "required_checks": diag_findings.get("required_checks", []),
    }

    model_estimates: Dict[str, Any] = {
        "repairability": repairability_findings,
        "sustainability": sustainability_findings,
        "decision": decision_findings,
        "memory_context": report.get("memory_context"),
    }

    persisted_input = {
        **validated_input.model_dump(),
        "user_id": user_id,
        "_report_meta": {
            "status": workflow_status,
            "confirmed_facts": confirmed_facts,
            "model_estimates": model_estimates,
            "warnings": top_warnings,
        },
    }

    session_record = AnalysisSession(
        analysis_id=analysis_id,
        user_input=persisted_input,
        agent_outputs=agents_dict,
        final_recommendation=final_rec,
    )
    db.add(session_record)
    db.commit()
    db.refresh(session_record)

    return AnalysisResponse(
        analysis_id=analysis_id,
        status=workflow_status,
        device_category=validated_input.device_category,
        brand=validated_input.brand,
        model=validated_input.model,
        confirmed_facts=confirmed_facts,
        model_estimates=model_estimates,
        agent_outputs=agents_dict,
        final_recommendation=final_rec,
        warnings=top_warnings,
        created_at=session_record.created_at.isoformat(),
    )


@router.get("/analysis/{analysis_id}", response_model=AnalysisResponse)
def get_analysis(analysis_id: str, db: Session = Depends(get_db)) -> AnalysisResponse:
    """Retrieve a saved AnalysisSession by analysis_id."""
    record = db.query(AnalysisSession).filter(AnalysisSession.analysis_id == analysis_id).first()
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Analysis session '{analysis_id}' not found.",
        )

    user_input = dict(record.user_input or {})
    meta = user_input.pop("_report_meta", {}) if isinstance(user_input.get("_report_meta"), dict) else {}
    saved_status = meta.get("status") or ("COMPLETE" if record.final_recommendation != "PENDING" else "PENDING_ORCHESTRATION")

    return AnalysisResponse(
        analysis_id=record.analysis_id,
        status=str(saved_status),
        device_category=user_input.get("device_category", "smartphone"),
        brand=user_input.get("brand"),
        model=user_input.get("model"),
        confirmed_facts=meta.get("confirmed_facts") or user_input,
        model_estimates=meta.get("model_estimates") or {},
        agent_outputs=record.agent_outputs or {},
        final_recommendation=record.final_recommendation,  # type: ignore[arg-type]
        warnings=meta.get("warnings") or [],
        created_at=record.created_at.isoformat(),
    )
