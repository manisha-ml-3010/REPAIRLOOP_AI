"""Image validation and preprocessing service for RepairLoop AI.

Used by:
- ``backend/routes/analysis.py`` for upload validation (MIME/format, size, corruption, EXIF).
- ``agents/diagnosis_agent.py`` for resizing and preprocessing device photos before vision inference.
"""

from __future__ import annotations

import base64
import io
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union

from pydantic import BaseModel, Field

ALLOWED_IMAGE_MIME_TYPES = {"image/jpeg", "image/png", "image/webp"}
ALLOWED_PIL_FORMATS = {"JPEG", "PNG", "WEBP"}
_FORMAT_TO_MIME = {
    "JPEG": "image/jpeg",
    "PNG": "image/png",
    "WEBP": "image/webp",
}
_EXT_TO_MIME = {
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".png": "image/png",
    ".webp": "image/webp",
}
MAX_IMAGE_BYTES = 10 * 1024 * 1024  # 10 MB
DEFAULT_MAX_DIMENSION = 1024
_EXIF_ORIENTATION_TAG = 274


class ImageValidationResult(BaseModel):
    """Structured image validation & metadata output aligned with AgentOutputContract."""

    is_valid: bool
    http_status_hint: int
    error: Optional[str] = None
    confirmed_facts: Dict[str, Any] = Field(default_factory=dict)
    evidence_sources: List[str] = Field(default_factory=list)
    assumptions: List[str] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)
    confidence_or_uncertainty: str = "Unverified"


class ImagePreprocessResult(BaseModel):
    """Structured preprocessed image output for the Diagnosis Agent vision model."""

    is_valid: bool
    http_status_hint: int
    error: Optional[str] = None
    confirmed_facts: Dict[str, Any] = Field(default_factory=dict)
    preprocessed_image: Dict[str, Any] = Field(default_factory=dict)
    evidence_sources: List[str] = Field(default_factory=list)
    assumptions: List[str] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)
    confidence_or_uncertainty: str = "Unverified"


def _detect_magic_format(raw_bytes: bytes) -> Optional[str]:
    if raw_bytes.startswith(b"\xff\xd8\xff"):
        return "JPEG"
    if raw_bytes.startswith(b"\x89PNG\r\n\x1a\n"):
        return "PNG"
    if len(raw_bytes) >= 12 and raw_bytes[:4] == b"RIFF" and raw_bytes[8:12] == b"WEBP":
        return "WEBP"
    return None


def _inspect_with_pillow(raw_bytes: bytes) -> Tuple[str, int, int, Optional[int], bool]:
    """Verify image integrity via Pillow and return (format, width, height, orientation, transposed)."""
    from PIL import Image, ImageOps

    with Image.open(io.BytesIO(raw_bytes)) as probe:
        detected_format = (probe.format or "").upper()
        probe.verify()

    with Image.open(io.BytesIO(raw_bytes)) as img:
        img.load()
        exif = img.getexif() if hasattr(img, "getexif") else None
        raw_orientation = exif.get(_EXIF_ORIENTATION_TAG) if exif is not None else None
        orientation: Optional[int] = int(raw_orientation) if raw_orientation is not None else None
        transposed_img = ImageOps.exif_transpose(img)
        if transposed_img is None:
            transposed_img = img
        width, height = transposed_img.size
        was_transposed = orientation is not None and orientation != 1

    return detected_format, width, height, orientation, was_transposed


def validate_image_bytes(
    raw_bytes: bytes,
    content_type: Optional[str] = None,
    max_bytes: int = MAX_IMAGE_BYTES,
) -> Dict[str, Any]:
    """Validate uploaded image bytes for format, size limit, corruption, and EXIF orientation.

    Args:
        raw_bytes: Raw image file bytes.
        content_type: Optional declared MIME type (e.g., ``'image/jpeg'``).
        max_bytes: Maximum permitted file size in bytes (defaults to 10 MB).

    Returns:
        Structured dictionary containing ``is_valid``, ``http_status_hint``,
        ``confirmed_facts``, ``evidence_sources``, ``assumptions``, ``warnings``,
        and ``confidence_or_uncertainty``.
    """
    warnings: List[str] = []
    assumptions: List[str] = [
        "Image validation checks container headers, pixel decodability, and EXIF orientation only; "
        "it cannot verify whether the device shown matches the declared model."
    ]

    if content_type is not None and content_type.lower() not in ALLOWED_IMAGE_MIME_TYPES:
        return ImageValidationResult(
            is_valid=False,
            http_status_hint=400,
            error=f"Unsupported image format '{content_type}'. Supported formats: JPEG, PNG, WEBP.",
            confirmed_facts={"declared_content_type": content_type, "file_size_bytes": len(raw_bytes)},
            evidence_sources=["image_service:mime_check"],
            assumptions=assumptions,
            warnings=["Rejected unsupported MIME type."],
            confidence_or_uncertainty="High — MIME type rejected against allowed formats.",
        ).model_dump()

    if len(raw_bytes) == 0:
        return ImageValidationResult(
            is_valid=False,
            http_status_hint=400,
            error="Uploaded image file is empty.",
            confirmed_facts={"declared_content_type": content_type, "file_size_bytes": 0},
            evidence_sources=["image_service:size_check"],
            assumptions=assumptions,
            warnings=["Uploaded file contains 0 bytes."],
            confidence_or_uncertainty="High — empty upload rejected.",
        ).model_dump()

    if len(raw_bytes) > max_bytes:
        return ImageValidationResult(
            is_valid=False,
            http_status_hint=413,
            error=f"Image exceeds maximum allowed size of {max_bytes // (1024 * 1024)} MB.",
            confirmed_facts={"declared_content_type": content_type, "file_size_bytes": len(raw_bytes)},
            evidence_sources=["image_service:size_check"],
            assumptions=assumptions,
            warnings=[f"File size {len(raw_bytes)} bytes exceeds limit of {max_bytes} bytes."],
            confidence_or_uncertainty="High — oversized upload rejected.",
        ).model_dump()

    try:
        detected_format, width, height, orientation, was_transposed = _inspect_with_pillow(raw_bytes)
    except ImportError:
        magic_format = _detect_magic_format(raw_bytes)
        if magic_format is None:
            return ImageValidationResult(
                is_valid=False,
                http_status_hint=400,
                error="Uploaded file is corrupted or does not match a valid JPEG, PNG, or WEBP header.",
                confirmed_facts={"declared_content_type": content_type, "file_size_bytes": len(raw_bytes)},
                evidence_sources=["image_service:magic_header_check"],
                assumptions=assumptions,
                warnings=["Pillow unavailable; magic-byte check failed."],
                confidence_or_uncertainty="Low — Pillow not installed; fallback header check failed.",
            ).model_dump()

        warnings.append("Pillow not installed; dimension and EXIF inspection skipped.")
        return ImageValidationResult(
            is_valid=True,
            http_status_hint=200,
            confirmed_facts={
                "detected_format": magic_format,
                "detected_mime_type": _FORMAT_TO_MIME[magic_format],
                "file_size_bytes": len(raw_bytes),
                "width_px": None,
                "height_px": None,
                "exif_orientation": None,
                "exif_transpose_needed": False,
            },
            evidence_sources=["image_service:magic_header_check"],
            assumptions=assumptions,
            warnings=warnings,
            confidence_or_uncertainty="Moderate — header validated without full pixel decode.",
        ).model_dump()
    except Exception as exc:
        return ImageValidationResult(
            is_valid=False,
            http_status_hint=400,
            error=f"Uploaded image is corrupted or unreadable: {exc}",
            confirmed_facts={"declared_content_type": content_type, "file_size_bytes": len(raw_bytes)},
            evidence_sources=["image_service:pillow_decode"],
            assumptions=assumptions,
            warnings=["Image failed PIL verify/decode."],
            confidence_or_uncertainty="High — corrupted or unreadable image bytes.",
        ).model_dump()

    if detected_format not in ALLOWED_PIL_FORMATS:
        return ImageValidationResult(
            is_valid=False,
            http_status_hint=400,
            error=f"Unsupported decoded image format '{detected_format}'. Supported formats: JPEG, PNG, WEBP.",
            confirmed_facts={
                "detected_format": detected_format,
                "declared_content_type": content_type,
                "file_size_bytes": len(raw_bytes),
            },
            evidence_sources=["image_service:pillow_decode"],
            assumptions=assumptions,
            warnings=[f"Decoded format '{detected_format}' is not permitted."],
            confidence_or_uncertainty="High — unsupported decoded image format.",
        ).model_dump()

    detected_mime = _FORMAT_TO_MIME[detected_format]
    if content_type and content_type.lower() != detected_mime:
        warnings.append(
            f"Declared MIME type '{content_type}' differs from actual decoded format '{detected_mime}'."
        )
    if width < 64 or height < 64:
        warnings.append(
            f"Low image resolution ({width}x{height}px); small cracks, port pins, or text labels may not be legible."
        )
    if was_transposed:
        warnings.append(f"Image contains non-default EXIF orientation ({orientation}); auto-rotation recommended.")

    return ImageValidationResult(
        is_valid=True,
        http_status_hint=200,
        confirmed_facts={
            "detected_format": detected_format,
            "detected_mime_type": detected_mime,
            "file_size_bytes": len(raw_bytes),
            "width_px": width,
            "height_px": height,
            "exif_orientation": orientation,
            "exif_transpose_needed": was_transposed,
        },
        evidence_sources=["image_service:pillow_verify_and_exif"],
        assumptions=assumptions,
        warnings=warnings,
        confidence_or_uncertainty="High — image bytes decoded and metadata verified.",
    ).model_dump()


def preprocess_image_for_vision(
    image_source: Union[bytes, str, Path],
    content_type: Optional[str] = None,
    max_dimension: int = DEFAULT_MAX_DIMENSION,
    output_format: str = "JPEG",
    include_base64: bool = False,
    include_bytes: bool = False,
    max_bytes: int = MAX_IMAGE_BYTES,
) -> Dict[str, Any]:
    """Validate, EXIF-orient, resize, and normalize an image for the Diagnosis Agent vision model.

    Args:
        image_source: Raw image bytes or local filesystem path to an image file.
        content_type: Optional MIME type (inferred from extension if a path is passed and omitted).
        max_dimension: Maximum width or height in pixels after aspect-preserving resize.
        output_format: Target encoding format for vision model input (``'JPEG'``, ``'PNG'``, or ``'WEBP'``).
        include_base64: Include base64-encoded preprocessed image payload in output dict.
        include_bytes: Include raw preprocessed ``bytes`` in output dict under ``processed_bytes``.
        max_bytes: Maximum accepted input file size in bytes.

    Returns:
        Structured dictionary with ``is_valid``, ``confirmed_facts``, ``preprocessed_image``,
        ``evidence_sources``, ``assumptions``, ``warnings``, and ``confidence_or_uncertainty``.
    """
    if max_dimension < 32:
        raise ValueError("max_dimension must be at least 32 pixels.")

    target_format = output_format.upper()
    if target_format not in ALLOWED_PIL_FORMATS:
        raise ValueError(f"Unsupported output_format '{output_format}'. Choose from JPEG, PNG, WEBP.")

    source_label = "raw_bytes"
    if isinstance(image_source, (str, Path)):
        path = Path(image_source)
        source_label = str(path)
        if not path.exists() or not path.is_file():
            return ImagePreprocessResult(
                is_valid=False,
                http_status_hint=404,
                error=f"Image file not found: '{path}'.",
                confirmed_facts={"image_path": str(path), "exists": False},
                preprocessed_image={},
                evidence_sources=["image_service:filesystem_check"],
                assumptions=["Visual inspection skipped because image file was not found."],
                warnings=[f"Image file '{path}' does not exist locally."],
                confidence_or_uncertainty="Unavailable — image path missing.",
            ).model_dump()
        if content_type is None:
            content_type = _EXT_TO_MIME.get(path.suffix.lower())
        raw_bytes = path.read_bytes()
    else:
        raw_bytes = image_source

    validation = validate_image_bytes(raw_bytes, content_type=content_type, max_bytes=max_bytes)
    if not validation["is_valid"]:
        return ImagePreprocessResult(
            is_valid=False,
            http_status_hint=validation["http_status_hint"],
            error=validation["error"],
            confirmed_facts={**validation["confirmed_facts"], "source": source_label},
            preprocessed_image={},
            evidence_sources=validation["evidence_sources"],
            assumptions=validation["assumptions"],
            warnings=validation["warnings"],
            confidence_or_uncertainty=validation["confidence_or_uncertainty"],
        ).model_dump()

    warnings = list(validation["warnings"])
    assumptions = list(validation["assumptions"])
    assumptions.append(
        f"Preprocessed to max dimension {max_dimension}px in {target_format} RGB for vision model compatibility."
    )

    try:
        from PIL import Image, ImageOps
    except ImportError as exc:  # pragma: no cover
        return ImagePreprocessResult(
            is_valid=False,
            http_status_hint=500,
            error=f"Pillow is required for image resizing/preprocessing: {exc}",
            confirmed_facts=validation["confirmed_facts"],
            preprocessed_image={},
            evidence_sources=validation["evidence_sources"],
            assumptions=assumptions,
            warnings=warnings + ["Pillow unavailable; preprocessing could not run."],
            confidence_or_uncertainty="Unavailable — Pillow dependency missing.",
        ).model_dump()

    with Image.open(io.BytesIO(raw_bytes)) as img:
        oriented = ImageOps.exif_transpose(img)
        if oriented is None:
            oriented = img
        orig_w, orig_h = oriented.size

        if target_format == "JPEG" and oriented.mode not in ("RGB", "L"):
            # Composite alpha channel onto neutral white background before JPEG encoding
            if oriented.mode in ("RGBA", "LA") or (oriented.mode == "P" and "transparency" in oriented.info):
                rgba = oriented.convert("RGBA")
                background = Image.new("RGB", rgba.size, (255, 255, 255))
                background.paste(rgba, mask=rgba.split()[3])
                oriented = background
            else:
                oriented = oriented.convert("RGB")
        elif oriented.mode == "P":
            oriented = oriented.convert("RGBA")

        resized = False
        if max(orig_w, orig_h) > max_dimension:
            oriented.thumbnail((max_dimension, max_dimension), Image.Resampling.LANCZOS)
            resized = True

        out_buf = io.BytesIO()
        if target_format in ("JPEG", "WEBP"):
            oriented.save(out_buf, format=target_format, quality=88)
        else:
            oriented.save(out_buf, format=target_format)
        processed_bytes = out_buf.getvalue()
        new_w, new_h = oriented.size

    preprocessed_payload: Dict[str, Any] = {
        "format": target_format,
        "mime_type": _FORMAT_TO_MIME[target_format],
        "width_px": new_w,
        "height_px": new_h,
        "size_bytes": len(processed_bytes),
        "resized": resized,
        "scale_factor": round(new_w / orig_w, 4) if orig_w else 1.0,
        "exif_stripped": True,
    }
    if include_base64:
        preprocessed_payload["base64_data"] = base64.b64encode(processed_bytes).decode("ascii")
    if include_bytes:
        preprocessed_payload["processed_bytes"] = processed_bytes

    return ImagePreprocessResult(
        is_valid=True,
        http_status_hint=200,
        confirmed_facts={**validation["confirmed_facts"], "source": source_label},
        preprocessed_image=preprocessed_payload,
        evidence_sources=validation["evidence_sources"] + ["image_service:exif_resize_preprocess"],
        assumptions=assumptions,
        warnings=warnings,
        confidence_or_uncertainty="High — image validated, EXIF-normalized, and preprocessed for vision inference.",
    ).model_dump()


def validate_and_preprocess_image(
    image_source: Union[bytes, str, Path],
    content_type: Optional[str] = None,
    max_dimension: int = DEFAULT_MAX_DIMENSION,
    include_base64: bool = False,
) -> Dict[str, Any]:
    """Convenience alias for validating and preprocessing a device image."""
    return preprocess_image_for_vision(
        image_source=image_source,
        content_type=content_type,
        max_dimension=max_dimension,
        include_base64=include_base64,
    )
