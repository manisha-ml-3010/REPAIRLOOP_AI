"""Shared Pydantic-compatible schema helpers for RepairLoop AI services.

Uses ``pydantic.BaseModel`` when Pydantic is installed (standard environment)
and provides a lightweight stdlib fallback so local unit checks still run cleanly
in minimal Python environments.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, is_dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Any, Dict, List

if TYPE_CHECKING:
    from pydantic import BaseModel, Field

    PYDANTIC_AVAILABLE = True
else:
    try:
        from pydantic import BaseModel, Field

        PYDANTIC_AVAILABLE = True
    except ImportError:  # pragma: no cover - fallback for minimal Python environments
        PYDANTIC_AVAILABLE = False

        def Field(default: Any = ..., **kwargs: Any) -> Any:
            default_factory = kwargs.get("default_factory")
            if default_factory is not None:
                return default_factory()
            return default

        class BaseModel:
            """Minimal stdlib BaseModel shim providing ``model_dump``."""

            def __init__(self, **data: Any) -> None:
                annotations = getattr(self.__class__, "__annotations__", {})
                for key in annotations:
                    if key in data:
                        value = data[key]
                    elif hasattr(self.__class__, key):
                        default_val = getattr(self.__class__, key)
                        if isinstance(default_val, list):
                            value = list(default_val)
                        elif isinstance(default_val, dict):
                            value = dict(default_val)
                        else:
                            value = default_val
                    else:
                        raise ValueError(f"Missing required field '{key}' for {self.__class__.__name__}")
                    setattr(self, key, value)
                for extra_key, extra_val in data.items():
                    if extra_key not in annotations:
                        setattr(self, extra_key, extra_val)

            def model_dump(self) -> Dict[str, Any]:
                result: Dict[str, Any] = {}
                for key in getattr(self.__class__, "__annotations__", {}):
                    val = getattr(self, key)
                    result[key] = _serialize_value(val)
                return result


def _serialize_value(value: Any) -> Any:
    if hasattr(value, "model_dump"):
        return value.model_dump()
    if is_dataclass(value):
        return asdict(value)
    if isinstance(value, list):
        return [_serialize_value(item) for item in value]
    if isinstance(value, dict):
        return {k: _serialize_value(v) for k, v in value.items()}
    return value


DEFAULT_KB_DIR = Path(__file__).resolve().parent.parent / "knowledge_base"


class ServiceProvenance(BaseModel):
    """Common provenance fields aligned with AgentOutputContract."""

    evidence_sources: List[str]
    assumptions: List[str]
    warnings: List[str]
    confidence_or_uncertainty: str


@dataclass(frozen=True)
class CompatibilityPolicy:
    """Explicit allowed compatibility status values for knowledge_base/parts.csv."""

    VALID_STATUSES: tuple[str, ...] = ("verified", "likely", "unknown", "incompatible")
