"""Local 1-page Technician Intake PDF and QR Code generators backed by ReportLab."""

from __future__ import annotations

import pathlib
import sys
from typing import Any

_REPO_ROOT = str(pathlib.Path(__file__).resolve().parents[2])
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from reports.intake_exporter import generate_intake_pdf, generate_intake_qr


def generate_local_pdf(report: dict[str, Any]) -> bytes:
    """Generate a compact 1-page Technician Intake Summary PDF via reports.intake_exporter."""
    return generate_intake_pdf(report)


def generate_local_qr(report: dict[str, Any]) -> bytes:
    """Generate a scannable PNG QR code summarizing the Technician Intake Sheet."""
    return generate_intake_qr(report)
