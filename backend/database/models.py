from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import CheckConstraint, Column, DateTime, Float, Integer, JSON, String, Text

from backend.database.connection import Base


def utc_now() -> datetime:
    """Return current UTC datetime."""
    return datetime.now(timezone.utc)


class Device(Base):
    """Reference device catalog entry."""

    __tablename__ = "devices"

    device_id = Column(Integer, primary_key=True, index=True)
    category = Column(String(32), nullable=False, index=True)  # smartphone | laptop
    brand = Column(String(100), nullable=True, index=True)
    model = Column(String(150), nullable=True, index=True)
    release_year = Column(Integer, nullable=True)
    source = Column(String(255), nullable=False)


class Part(Base):
    """Replacement part record with explicit compatibility state and source metadata."""

    __tablename__ = "parts"
    __table_args__ = (
        CheckConstraint(
            "compatibility_status IN ('verified', 'likely', 'unknown', 'incompatible')",
            name="ck_parts_compatibility_status",
        ),
    )

    part_id = Column(Integer, primary_key=True, index=True)
    device_model = Column(String(150), nullable=False, index=True)
    part_name = Column(String(200), nullable=False, index=True)
    compatibility_status = Column(String(20), nullable=False, default="unknown")
    price = Column(Float, nullable=True)
    currency = Column(String(10), nullable=True)
    supplier = Column(String(150), nullable=True)
    source = Column(String(255), nullable=False)
    date_checked = Column(String(32), nullable=False)


class Guide(Base):
    """Repair guide record with source and verification date metadata."""

    __tablename__ = "guides"

    guide_id = Column(Integer, primary_key=True, index=True)
    device_model = Column(String(150), nullable=False, index=True)
    issue = Column(String(255), nullable=False, index=True)
    procedure_summary = Column(Text, nullable=False)
    source_url = Column(String(500), nullable=True)
    date_checked = Column(String(32), nullable=False)


class AnalysisSession(Base):
    """Persisted analysis session storing user input, agent outputs, and final recommendation."""

    __tablename__ = "analysis_sessions"

    id = Column(Integer, primary_key=True, index=True)
    analysis_id = Column(String(64), unique=True, nullable=False, index=True)
    user_input = Column(JSON, nullable=False)
    agent_outputs = Column(JSON, nullable=False, default=dict)
    final_recommendation = Column(String(64), nullable=False, default="PENDING")
    created_at = Column(DateTime(timezone=True), nullable=False, default=utc_now)
