from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel, Field

DeviceCategory = Literal["smartphone", "laptop"]


class AnalysisRequest(BaseModel):
    """Validated user input for a device repair/reuse/recycle assessment."""

    device_category: DeviceCategory
    brand: Optional[str] = Field(default=None, max_length=100)
    model: Optional[str] = Field(default=None, max_length=150)
    symptom_description: str = Field(..., min_length=3, max_length=2000)
    image_filename: Optional[str] = None
    image_content_type: Optional[str] = None
    image_size_bytes: Optional[int] = Field(default=None, ge=0)
