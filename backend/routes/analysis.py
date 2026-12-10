from __future__ import annotations

import io
import uuid
from typing import Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from backend.database.connection import get_db
from backend.database.models import AnalysisSession
from backend.schemas.requests import AnalysisRequest, DeviceCategory
from backend.schemas.responses import AnalysisResponse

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
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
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


@router.post("/analyze", response_model=AnalysisResponse, status_code=status.HTTP_201_CREATED)
async def create_analysis(
    device_category: DeviceCategory = Form(...),
    symptom_description: str = Form(..., min_length=3, max_length=2000),
    brand: Optional[str] = Form(default=None),
    model: Optional[str] = Form(default=None),
    image: Optional[UploadFile] = File(default=None),
    db: Session = Depends(get_db),
) -> AnalysisResponse:
    """Validate input & image, persist an AnalysisSession, and return an orchestrator-ready response."""
    image_filename: Optional[str] = None
    image_content_type: Optional[str] = None
    image_size_bytes: Optional[int] = None

    if image is not None:
        raw_bytes = await image.read()
        _validate_image_bytes(raw_bytes, image.content_type)
        image_filename = image.filename
        image_content_type = image.content_type
        image_size_bytes = len(raw_bytes)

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
    session_record = AnalysisSession(
        analysis_id=analysis_id,
        user_input=validated_input.model_dump(),
        agent_outputs={},
        final_recommendation="PENDING",
    )
    db.add(session_record)
    db.commit()
    db.refresh(session_record)

    return AnalysisResponse(
        analysis_id=analysis_id,
        status="PENDING_ORCHESTRATION",
        device_category=validated_input.device_category,
        brand=validated_input.brand,
        model=validated_input.model,
        confirmed_facts={
            "device_category": validated_input.device_category,
            "brand": validated_input.brand,
            "model": validated_input.model,
            "symptom_description": validated_input.symptom_description,
            "image_uploaded": image is not None,
            "image_filename": image_filename,
        },
        model_estimates={},
        agent_outputs={},
        final_recommendation="PENDING",
        warnings=["Orchestrator pipeline not yet attached; session persisted for downstream processing."],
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

    user_input = record.user_input or {}
    return AnalysisResponse(
        analysis_id=record.analysis_id,
        status="COMPLETED" if record.final_recommendation != "PENDING" else "PENDING_ORCHESTRATION",
        device_category=user_input.get("device_category", "smartphone"),
        brand=user_input.get("brand"),
        model=user_input.get("model"),
        confirmed_facts=user_input,
        model_estimates={},
        agent_outputs=record.agent_outputs or {},
        final_recommendation=record.final_recommendation,  # type: ignore[arg-type]
        warnings=[],
        created_at=record.created_at.isoformat(),
    )
